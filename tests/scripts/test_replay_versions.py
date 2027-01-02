"""The two-version replay gate: a document that moved, or one only a side holds, is a difference.

The whole gate replays every scenario twice and is run by hand (testing § 6,
*Two versions*); here its comparison runs on one replay and an edited copy,
and its other parts on what they are given.
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import sys
from pathlib import Path

import pytest
from helpers.paths import FIXTURES, REPO_ROOT
from pydantic import AliasChoices, BaseModel, Field

from gpx_to_trip import overpass
from gpx_to_trip.prefetch import fetch
from gpx_to_trip.runs import open_run
from gpx_to_trip_tools import replay_scenario

_spec = importlib.util.spec_from_file_location(
    "replay_versions", REPO_ROOT / "scripts" / "testing" / "replay_versions.py"
)
replay_versions = importlib.util.module_from_spec(_spec)
sys.modules["replay_versions"] = replay_versions
_spec.loader.exec_module(replay_versions)


def _refused(*args, **kwargs):
    raise AssertionError("a request was sent")


@pytest.fixture(scope="module")
def route_2(tmp_path_factory):
    """Route 2 replayed once: its run, and the worker's row for it."""
    work = tmp_path_factory.mktemp("route-2")
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(overpass.urllib.request, "urlopen", _refused)
        patch.setattr(fetch.urllib.request, "urlopen", _refused)
        patch.setattr(fetch, "MIN_INTERVAL_S", 0.0)
        row = replay_versions.worker([FIXTURES / "scenarios" / "route-2"], work)["route-2"]
    return row, Path(row["run"]) if row["run"] else None


@pytest.fixture(scope="module")
def route_2_twice(tmp_path_factory, route_2):
    """Route 2 replayed a second time into another work folder: the worker's row.

    Its path is as long as the first's, as `replay_versions`' two sides are
    (`a/w0`, `b/w0`): `save-research-plan` reports a brief's bytes, and a brief
    names its run's path.
    """
    work = tmp_path_factory.mktemp("route-2")
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(overpass.urllib.request, "urlopen", _refused)
        patch.setattr(fetch.urllib.request, "urlopen", _refused)
        patch.setattr(fetch, "MIN_INTERVAL_S", 0.0)
        again = replay_versions.worker([FIXTURES / "scenarios" / "route-2"], work)["route-2"]
    return route_2[0], again


def _responses(row: dict) -> Path:
    return Path(row["places"][1]) / replay_versions.RESPONSES


def _names(a: dict, b: dict) -> tuple[str, ...]:
    return (Path(a["run"]).name, Path(b["run"]).name, *a["places"], *b["places"])


def _edited_responses(a: dict, b: dict, tmp_path: Path) -> Path:
    """A copy of ``b``'s responses: one value of `propose-stages`' changed, `save-report`'s gone."""
    copy = tmp_path / "responses"
    shutil.copytree(_responses(b), copy)
    proposed = next(copy.glob("*-propose-stages.json"))
    envelope = json.loads(proposed.read_text(encoding="utf-8"))
    envelope["message"] = "x" * 200
    proposed.write_text(json.dumps(envelope), encoding="utf-8")
    next(copy.glob("*-save-report.json")).unlink()
    return copy


def test_two_replays_of_one_version_answer_alike(route_2_twice):
    a, b = route_2_twice
    assert a["whole"] and b["whole"]
    assert len(list(_responses(a).glob("*.json"))) > 40
    assert replay_versions.compare_responses(_responses(a), _responses(b), _names(a, b)) == {}
    result = replay_versions.report("HEAD", {"route-2": a}, {"route-2": b})
    row = result["scenarios"]["route-2"]
    assert row["responses_compared"] and row["responses"] == {} and row["documents"] == {}
    assert replay_versions.passed(result)
    assert "no document or response differs" in replay_versions.render(result)


def test_a_changed_response_and_a_step_one_side_lacks_are_differences(route_2_twice, tmp_path):
    a, b = route_2_twice
    copy = _edited_responses(a, b, tmp_path)
    found = replay_versions.compare_responses(_responses(a), copy, _names(a, b))
    (proposed,) = [p for p in found if p.endswith("-propose-stages")]
    (closed,) = [p for p in found if p.endswith("-save-report")]
    assert proposed.startswith("responses/") and found[closed] == ["only before"]
    (line,) = [x for x in found[proposed] if x.startswith("/message:")]
    whole = replay_versions.compare_responses(_responses(a), copy, _names(a, b), width=None)
    (full,) = [x for x in whole[proposed] if x.startswith("/message:")]
    assert len(line) < len(full) and full.endswith("x" * 80 + '"')


def test_an_expected_response_difference_is_counted_and_the_others_kept(route_2_twice, tmp_path):
    a, b = route_2_twice
    copy = _edited_responses(a, b, tmp_path)
    found = replay_versions.compare_responses(_responses(a), copy, _names(a, b))
    pattern = "responses/*-propose-stages::/message: *"
    hits: dict[str, int] = {}
    left, gone = replay_versions.sift(found, [pattern], hits)
    assert gone == 1 and hits == {pattern: 1}
    assert [p for p in left if p.endswith("-save-report")] and not [
        p for p in left if p.endswith("-propose-stages")
    ]


def test_a_side_answering_with_its_short_view_is_not_compared(route_2_twice):
    a, b = route_2_twice
    result = replay_versions.report("HEAD", {"route-2": {**a, "whole": False}}, {"route-2": b})
    row = result["scenarios"]["route-2"]
    assert not row["responses_compared"] and row["responses"] is None
    assert replay_versions.passed(result)
    assert "responses not compared" in replay_versions.render(result)


def _copy(route_2, tmp_path) -> tuple[Path, Path]:
    _, original = route_2
    copy = tmp_path / "b" / original.name
    shutil.copytree(original, copy)
    return original, copy


def test_a_replay_that_held_names_no_failing_step(route_2):
    row, _ = route_2
    assert row["held"], row
    assert row["first_failing"] is None
    assert row["properties_failed"] == []


def test_a_moved_place_and_a_missing_document_are_differences(route_2, tmp_path):
    original, copy = _copy(route_2, tmp_path)
    assert replay_versions.compare(original, copy) == {}

    places = copy / "places" / "places-001.json"
    data = json.loads(places.read_text(encoding="utf-8"))
    data["places"][0]["at_km"] += 0.03
    places.write_text(json.dumps(data), encoding="utf-8")
    gone = "validation/validation-001.json"
    (copy / gone).unlink()
    rows = [r for r in open_run(copy).documents() if r["path"] != gone]
    lines = "".join(json.dumps(r) + "\n" for r in rows)
    (copy / "documents.jsonl").write_text(lines, encoding="utf-8")

    found = replay_versions.compare(original, copy)
    assert any(line.startswith("/places[0]/at_km:") for line in found["places/places-001.json"])
    assert found[gone] == ["only before"]


def test_the_report_is_compared_as_text(route_2, tmp_path):
    original, copy = _copy(route_2, tmp_path)
    report = next(p for p in replay_versions.documents(copy) if p.startswith("report"))
    path = copy / report
    lines = path.read_text(encoding="utf-8").splitlines()
    changed = next(i for i, line in enumerate(lines) if line.strip())
    lines[changed] = "A line the change wrote."
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    found = replay_versions.compare(original, copy)
    assert list(found) == [report]
    assert f"{changed + 1}: + A line the change wrote." in found[report]
    assert any(line.startswith(f"{changed + 1}: - ") for line in found[report])


def test_two_replays_crossing_a_minute_differ_in_nothing(route_2, tmp_path):
    original, copy = _copy(route_2, tmp_path)
    report = next(p for p in replay_versions.documents(copy) if p.startswith("report"))
    path = copy / report
    text = path.read_text(encoding="utf-8")
    assert " UTC." in text
    path.write_text(
        replay_scenario.WRITTEN_ON.sub(r"\g<1>2031-01-01 00:00\2", text),
        encoding="utf-8",
    )
    assert path.read_text(encoding="utf-8") != text
    assert replay_versions.compare(original, copy) == {}


def test_a_repaired_stamp_is_the_clock_and_a_repaired_value_is_not():
    normalised = replay_scenario._normalised
    stamp = {"field": "sources.s-1.retrieved_at", "was": "2026-12-23", "now": "2026-12-26T10:03Z"}
    value = {"field": "candidates.c-1.category", "was": "cafe", "now": "restaurant"}
    assert "now" not in normalised(stamp, ())
    assert normalised(value, ())["now"] == "restaurant"


@pytest.mark.parametrize(
    ("message", "slower", "other"),
    [
        (
            "Prefetched 12 references for 9 candidates in 0.0 s, 0 failed.",
            "Prefetched 12 references for 9 candidates in 0.1 s, 0 failed.",
            "Prefetched 13 references for 9 candidates in 0.0 s, 0 failed.",
        ),
        (
            " 7 categories: 6 from cache (under 1 h old), 1 queried (0 s).",
            " 7 categories: 6 from cache (under 1 h old), 1 queried (3 s).",
            " 7 categories: 5 from cache (under 1 h old), 2 queried (0 s).",
        ),
    ],
)
def test_the_seconds_a_message_says_it_took_are_no_difference(message, slower, other):
    normalised = replay_scenario._normalised
    assert normalised(message, ()) == normalised(slower, ())
    assert normalised(message, ()) != normalised(other, ())


def test_a_duration_that_is_a_result_is_compared():
    normalised = replay_scenario._normalised
    assert normalised("The climb takes 40 s", ()) != normalised("The climb takes 50 s", ())


def test_a_long_changed_value_is_cut_unless_whole():
    differences = replay_scenario.differences
    old, new = {"note": "a" * 200}, {"note": "a" * 199 + "b"}
    (cut,) = differences(old, new)
    (whole,) = differences(old, new, width=None)
    assert "b" not in cut
    assert whole.endswith('b"') and len(whole) > 400


def test_text_differences_name_each_line_by_its_number():
    assert replay_versions.text_differences("a\nb\nc\n", "a\nB\nc\nd\n") == [
        "2: - b",
        "2: + B",
        "4: + d",
    ]


def test_an_expected_difference_is_counted_and_left_out():
    found = {
        "stages/stages-001.json": ["/days[0]/day_part: added", "/days[0]/km: 1 -> 2"],
        "validation/validation-001.json": ["/checks: 22 items, now 23"],
        "plan/plan-001.json": ["/days[0]/day_part: added"],
    }
    expected = ["*/day_part: added", "validation/*::*: 22 items, now 23", "*/never: added"]
    hits: dict[str, int] = {}
    left, gone = replay_versions.sift(found, expected, hits)
    assert left == {"stages/stages-001.json": ["/days[0]/km: 1 -> 2"]}
    assert gone == 3
    assert hits == {"*/day_part: added": 2, "validation/*::*: 22 items, now 23": 1}


def test_a_pattern_narrowed_to_documents_leaves_the_others():
    found = {"plan/plan-001.json": ["/checks: 22 items, now 23"]}
    left, gone = replay_versions.sift(found, ["validation/*::*: 22 items, now 23"], {})
    assert left == found and gone == 0


def test_the_first_failing_step_is_the_first_not_as_recorded():
    steps = [
        {
            "seq": 1,
            "command": "new-run",
            "recorded": "ok",
            "status": "ok",
            "as_recorded": True,
            "broken": [],
            "message": "Created.",
        },
        {
            "seq": 7,
            "command": "select-variant",
            "recorded": "ok",
            "status": "error",
            "as_recorded": False,
            "broken": [],
            "message": "No variant 1d.",
        },
        {
            "seq": 8,
            "command": "resolve-stops",
            "recorded": "ok",
            "status": "error",
            "as_recorded": False,
            "broken": ["x missing"],
            "message": "No selection.",
        },
    ]
    first = replay_versions._first_failing(steps)
    assert (first["seq"], first["command"], first["status"]) == (7, "select-variant", "error")
    assert replay_versions._first_failing(steps[:1]) is None
    broken = [{**steps[0], "broken": ["stage_count_ruled_out missing"]}]
    assert replay_versions._first_failing(broken)["broken"] == ["stage_count_ruled_out missing"]


def test_a_scenario_the_ref_lacks_is_new_and_passes(tmp_path):
    before = replay_versions.worker([tmp_path / "scenarios" / "added"], tmp_path / "a")
    assert before == {"added": {"run": None, "held": None, "error": None, "absent": True}}
    after = {"added": {"run": None, "held": True, "error": None}}
    result = replay_versions.report("HEAD", before, after)
    row = result["scenarios"]["added"]
    assert row["new"] and row["held"] == {"worktree": True}
    assert replay_versions.passed(result)
    assert "new, not at HEAD" in replay_versions.render(result)


class _Stop(BaseModel):
    """A stored shape whose field was renamed: the old name still read."""

    minutes: int = Field(validation_alias=AliasChoices("minutes", "minutes"))


def test_a_renamed_field_read_through_the_newer_model_is_no_difference():
    old, new = {"minutes": 20}, {"minutes": 20}
    assert replay_versions._through(_Stop, old) == replay_versions._through(_Stop, new)
    refused = replay_versions._through(_Stop, {"minutes": "twenty"})
    assert list(refused) == ["<unreadable>"] and refused["<unreadable>"].startswith("_Stop: ")


def test_read_through_names_a_kind_and_a_model():
    kind, model = replay_versions.read_through("validation=pydantic:BaseModel")
    assert (kind, model) == ("validation", BaseModel)
    with pytest.raises(ValueError):
        replay_versions.read_through("validation")


def test_a_ref_is_its_package_its_fixtures_and_its_tracks(tmp_path):
    root = replay_versions._source("HEAD", tmp_path)
    assert (root / "src" / "gpx_to_trip" / "__init__.py").is_file()
    assert (root / "tests" / "fixtures" / "scenarios" / "route-1" / "scenario.json").is_file()
    assert (root / "example" / "single-day.gpx").is_file()
    assert replay_versions._source(replay_versions.WORKTREE, tmp_path) == REPO_ROOT


def _run_with(tmp_path: Path, name: str, ms: float) -> str:
    """A run folder with no document, whose one call to `propose-stages` took ``ms``."""
    run = tmp_path / name
    run.mkdir()
    event = {"kind": "tool_call", "command": "propose-stages", "duration_ms": ms}
    (run / "events.jsonl").write_text(json.dumps(event) + "\n", encoding="utf-8")
    (run / "manifest.json").write_text('{"documents": []}', encoding="utf-8")
    return str(run)


def test_repeated_times_are_the_medians_of_the_rounds(tmp_path):
    def row(name: str, ms: float) -> dict:
        return {"s": {"run": _run_with(tmp_path, name, ms), "held": True, "error": None}}

    repeated = [
        {
            "HEAD": (row(f"a{i}", a), {"wall_s": wall, "cpu_s": wall - 1}),
            "worktree": (row(f"b{i}", b), {"wall_s": wall - 2, "cpu_s": wall - 3}),
        }
        for i, (a, b, wall) in enumerate(
            [(100.0, 90.0, 10.0), (300.0, 80.0, 12.0), (200.0, 70.0, 20.0)]
        )
    ]
    first = repeated[0]
    result = replay_versions.report(
        "HEAD", first["HEAD"][0], first["worktree"][0], repeated=repeated
    )
    assert result["repeat"] == 3
    assert result["time_ms"]["propose-stages"] == {"HEAD": 200.0, "worktree": 80.0}
    assert result["process_s"]["HEAD"]["wall_s"] == [10.0, 12.0, 20.0]
    text = replay_versions.render(result)
    assert "median of 3 replays each" in text
    assert "The whole replay, wall: HEAD 12.0 s (10.0–20.0); worktree 10.0 s (8.0–18.0)" in text
    assert "The whole replay, CPU: HEAD 11.0 s (9.0–19.0); worktree 9.0 s (7.0–17.0)" in text


def test_without_repeats_no_time_is_reported(tmp_path):
    before = {"s": {"run": _run_with(tmp_path, "a", 120.0), "held": True, "error": None}}
    after = {"s": {"run": _run_with(tmp_path, "b", 60.0), "held": True, "error": None}}
    result = replay_versions.report("HEAD", before, after)
    assert result["repeat"] == 0 and result["time_ms"] == {} and result["process_s"] == {}
    assert "| Command |" not in replay_versions.render(result)


def test_a_failed_worker_leaves_the_other_scenarios_reported(tmp_path, monkeypatch):
    """One process a scenario and version: a crash is that scenario's, on that side alone."""
    started = []

    def replayed(root, names, work):
        (name,) = names
        side = work.parent.name
        started.append((side, name))
        if (side, name) == ("b", "route-1"):
            raise ValueError("the worker failed: boom")
        run = tmp_path / f"{side}-{name}"
        run.mkdir()
        (run / "manifest.json").write_text('{"documents": []}', encoding="utf-8")
        return {name: {"run": str(run), "held": True, "error": None}}, {}

    monkeypatch.setattr(replay_versions, "_source", lambda ref, folder: folder)
    monkeypatch.setattr(replay_versions, "run_version", replayed)
    monkeypatch.setattr(replay_versions, "jobs", lambda: 1)
    done = replay_versions.at_once("HEAD", ["route-1", "multi-day"], tmp_path)
    assert started == [
        ("a", "multi-day"),
        ("b", "multi-day"),
        ("a", "route-1"),
        ("b", "route-1"),
    ], "the longest scenario first"

    result = replay_versions.report("HEAD", done["HEAD"], done["worktree"])
    assert list(result["scenarios"]) == ["multi-day", "route-1"]
    assert result["scenarios"]["multi-day"]["documents"] == {}
    assert result["scenarios"]["route-1"]["held"] == {"HEAD": True, "worktree": False}
    assert not replay_versions.passed(result)
    text = replay_versions.render(result)
    assert "**route-1**: not compared" in text and "boom" in text


def test_one_path_changed_in_two_scenarios_is_one_row():
    def row(documents, responses):
        return {"documents": documents, "responses": responses}

    scenarios = {
        "one": row(
            {
                "stages/stages-001.json": ["/days[0]/km: 1 -> 2", "/days[1]/km: 3 -> 4"],
                "report/report-001.md": ["3: - was", "3: + is"],
            },
            {"responses/7-fit-stops": ["/data/days[0]/km: 1 -> 2"]},
        ),
        "two": row(
            {"stages/stages-001.json": ["/days[4]/km: 5 -> 6", "/days: 3 items, now 4"]},
            {"responses/8-save-plan": ["only after"]},
        ),
        "not-compared": row(None, None),
    }
    kinds = {
        "one": {"stages/stages-001.json": "stages", "report/report-001.md": "report"},
        "two": {"stages/stages-001.json": "stages"},
    }
    rows = replay_versions.grouped(scenarios, kinds)
    assert [(r["key"], r["lines"], r["scenarios"]) for r in rows] == [
        ("km", 4, ["one", "two"]),
        ("(text)", 2, ["one"]),
        ("(only after)", 1, ["two"]),
        ("days", 1, ["two"]),
    ]
    assert rows[0]["kinds"] == ["fit-stops response", "stages"]
    assert rows[0]["example"] == "one stages/stages-001.json /days[0]/km: 1 -> 2"


def test_the_table_opens_the_report_and_the_lists_follow_only_in_full(route_2_twice, tmp_path):
    a, b = route_2_twice
    folder = tmp_path / "b"
    folder.mkdir()
    _edited_responses(a, b, folder)
    edited = {**b, "places": [b["places"][0], str(folder)]}
    result = replay_versions.report("HEAD", {"route-2": a}, {"route-2": edited})
    short, full = replay_versions.render(result), replay_versions.render(result, full=True)
    assert short.index("| message | propose-stages response | 1 | 1 |") < short.index("**route-2**")
    assert "  - `responses/" not in short and "  - `responses/" in full


def test_the_versions_alternate_which_goes_first(tmp_path, monkeypatch):
    order = []

    def replayed(root, names, work):
        order.append(work.parent.name)
        return {}, {"wall_s": 1.0, "cpu_s": 1.0}

    monkeypatch.setattr(replay_versions, "_source", lambda ref, folder: folder)
    monkeypatch.setattr(replay_versions, "run_version", replayed)
    done = replay_versions.rounds("HEAD", ["s"], tmp_path, 3)
    assert order == ["a", "b", "b", "a", "a", "b"]
    assert [list(r) for r in done] == [["HEAD", "worktree"]] * 3
