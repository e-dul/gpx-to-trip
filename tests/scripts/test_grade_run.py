"""Testing § 4: the shared graders (scripts/testing/grade_run.py).

Each property passes a good case and fails a deliberately bad one. The good
case is a run built offline through the tools (new-run, save-request,
resolve-stops, propose-stages, select-variant, save-plan, validate-plan,
export-days), so it holds the documents as they write them today; each bad
case edits one document of a copy of it. The rider's turn reads a closed run's
dialogue, so its cases are small closed runs built by hand, and recorded
closes replayed from scrubbed fixtures.
"""

from __future__ import annotations

import contextlib
import io
import json
import shutil
from collections.abc import Callable
from pathlib import Path

import pytest
from helpers.cli_helpers import _found
from helpers.paths import FIXTURES, REPO_ROOT

from gpx_to_trip.cli import main
from gpx_to_trip.models.stops import candidate_id
from gpx_to_trip.runs import create_run, open_run
from gpx_to_trip_tools import grade_run as grade

TRACK_KM = 64.651
STOP_LINE = "Zamek Grodno, 20 min"
LOCK_LINE = "snack at Biedronka"
RADIUS = {"overnight": 4000.0, "attraction": 500.0, "supplies": 300.0, "food": 300.0}


# --- the good case, built through the tools ------------------------------------------


def _call(*argv: str) -> dict:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = main(list(argv), full=True)
    envelope = json.loads(out.getvalue())
    assert code == 0, envelope
    return envelope


def _write(path: Path, document: dict) -> str:
    path.write_text(json.dumps(document), encoding="utf-8")
    return str(path)


def _build(base: Path) -> Path:
    """A one-day run carried to an export, with a stop the rider gave minutes and a lock."""
    run = _call("new-run", "--slug", "graded", "--runs-dir", str(base / "runs"))["data"]["path"]
    opened = open_run(run)
    places = [
        _found("Zamek Grodno", 38.0, category="attraction", osm_id=1),
        _found("Biedronka", 50.0, category="supplies", osm_id=2),
        *(
            _found(f"Bar {km}", km + 0.5, category="food", osm_id=100 + km)
            for km in range(0, 65, 3)
        ),
    ]
    categories = {
        name: {
            "radius_m": radius,
            "status": "ok",
            "found": sum(p["category"] == name for p in places),
        }
        for name, radius in RADIUS.items()
    }
    found = opened.write_document(
        "places",
        {"length_km": TRACK_KM, "categories": categories, "places": places},
        directory="places",
        parameters={"categories": ",".join(sorted(RADIUS))},
    )
    opened.write_document(
        "sources",
        [
            {
                "id": f"osm-{name}-1",
                "title": f"OpenStreetMap {name} data near the route",
                "publisher": "OpenStreetMap contributors, via the Overpass API",
                "claim": f"{name} places",
                "tier": "crowd_sourced",
            }
            for name in RADIUS
        ],
        directory="places",
        derived_from=[found.relative],
    )
    bins = [
        {
            "from_km": float(km),
            "to_km": min(float(km + 1), TRACK_KM),
            "ascent_m": 5.0,
            "counts": {
                "overnight": 0,
                "attraction": int(km == 38),
                "supplies": int(km == 50),
                "food": int(km % 3 == 0),
            },
        }
        for km in range(65)
    ]
    opened.write_document(
        "route-bins",
        {"bin_km": 1.0, "categories": categories, "bins": bins},
        directory="places",
        derived_from=[found.relative],
    )
    request = {
        "title": "Graded",
        "track": "example/single-day.gpx",
        "start_date": "2026-11-28",
        "default_start_time": "09:00",
        "rider": {"avg_speed_kmh": 20.0},
        "limits": {"max_distance_km": 80.0, "max_finish_time": "18:00"},
        "mandatory_stops": [STOP_LINE],
        "locked_decisions": [LOCK_LINE],
    }
    record = {
        "request": request,
        "stated": {
            "title": "graded",
            "start_date": "Saturday the 28th",
            "default_start_time": "start at nine",
            "rider.avg_speed_kmh": "about 20 km/h",
            "limits.max_distance_km": "up to 80 km",
            "limits.max_finish_time": "done by six",
        },
        "quotes": {
            "mandatory_stops": {STOP_LINE: [STOP_LINE]},
            "locked_decisions": {LOCK_LINE: [f"{LOCK_LINE}, that stays"]},
        },
        "source": "conversation with the rider",
    }
    _call("save-request", _write(base / "record.json", record), "--run", run)
    readings = [
        {
            "candidate_id": candidate_id("mandatory_stops", STOP_LINE),
            "name": "Zamek Grodno",
            "kind": "attraction",
            "minutes": 20,
        },
        {
            "candidate_id": candidate_id("locked_decisions", LOCK_LINE),
            "name": "Biedronka",
            "kind": "resupply",
        },
    ]
    _call("resolve-stops", _write(base / "readings.json", {"readings": readings}), "--run", run)
    proposed = _call("propose-stages", "--run", run)
    chosen = {"variant_id": proposed["data"]["variants"][0]["variant_id"], "reason": "The one day."}
    _call("select-variant", _write(base / "selection.json", chosen), "--run", run)
    saved = _call(
        "save-plan",
        _write(base / "plan.json", {"title": "Graded", "request": request}),
        "--run",
        run,
    )
    _call("validate-plan", saved["data"]["path"], "--run", run)
    _call("export-days", str(REPO_ROOT / "example" / "single-day.gpx"), "--run", run)
    return Path(run)


@pytest.fixture(scope="module")
def built(tmp_path_factory) -> Path:
    return _build(tmp_path_factory.mktemp("built"))


@pytest.fixture
def run(built, tmp_path) -> Path:
    """A copy of the built run, for one bad case to edit."""
    return Path(shutil.copytree(built, tmp_path / "runs" / built.name))


def _outcome(run: Path, prop: str, record: str = "driven") -> grade.Outcome:
    return grade.PROPERTIES[prop](grade.Run(run), record)


def _edit(run: Path, relative: str, change: Callable[[dict], object]) -> None:
    path = run / relative
    document = json.loads(path.read_text(encoding="utf-8"))
    change(document)
    path.write_text(json.dumps(document), encoding="utf-8")


def _edit_rows(run: Path, change: Callable[[list[dict]], object]) -> None:
    """The run's rows changed in place, in ``documents.jsonl`` (D-45)."""
    path = run / "documents.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    change(rows)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def test_the_grader_reads_the_rows_the_package_reads_in_either_place(tmp_path):
    """``document_rows`` restates ``Run.documents``' rule standard-library only (D-45)."""
    made = create_run("rows", runs_dir=tmp_path)
    made.write_document("places", {}, directory="places")
    made.write_document("areas", {}, directory="plans", discriminator="cafe")
    new = open_run(made.path).documents()
    assert grade.document_rows(made.path) == new
    assert list(grade.Run(made.path).rows.values()) == new

    manifest = json.loads(made.manifest_path.read_text(encoding="utf-8"))
    made.manifest_path.write_text(json.dumps({**manifest, "documents": new[:1]}))
    made.documents_path.write_text(json.dumps(new[1]) + "\n", encoding="utf-8")
    assert grade.document_rows(made.path) == open_run(made.path).documents() == new


def _add_version(run: Path, kind: str, source: str, target: str, change: Callable[[dict], object]):
    """A later version of a document, as its tool would row it, from a copy of an earlier one."""
    shutil.copy(run / source, run / target)
    _edit(run, target, change)

    def row(rows: list[dict]):
        (old,) = [r for r in rows if r["path"] == source]
        rows.append({**old, "path": target, "number": old["number"] + 1, "supersedes": source})

    _edit_rows(run, row)


def _plan(run: Path) -> str:
    return grade.Run(run).newest("plan")["path"]


def _validation(run: Path) -> str:
    return grade.Run(run).newest("validation")["path"]


def _stop(plan: dict, line_start: str) -> dict:
    return next(
        s
        for d in plan["days"]
        for s in d["stops"]
        if (s.get("notes") or "").find(line_start) >= 0 or s.get("name") == line_start
    )


def test_a_run_built_through_the_tools_passes_every_property(built):
    outcomes = {o.property: o for o in grade.grade(built)}

    assert set(outcomes) == set(grade.PROPERTIES)
    assert {p: o.outcome for p, o in outcomes.items() if o.outcome != "pass"} == {
        "rider_turn_after_last_save": "skip",  # the run is open
        "source_minutes_cite_a_finding": "skip",  # every stop's minutes are the rider's
    }, outcomes
    assert outcomes["stated_minutes_stand"].message.startswith("1 line(s)")
    assert outcomes["lock_is_kept"].message.startswith("1 lock(s)")


# --- each property's bad case ----------------------------------------------------------


def test_stated_minutes_fail_when_the_plan_gives_the_stop_other_minutes(run):
    _edit(run, _plan(run), lambda plan: _stop(plan, "Zamek Grodno").update(minutes=10.0))

    outcome = _outcome(run, "stated_minutes_stand")

    assert outcome.outcome == "fail"
    assert "20 stated, planned 10 (rider)" in outcome.message


def test_stated_minutes_fail_when_a_rule_takes_them_and_pass_when_the_line_is_unresolved(run):
    _edit(
        run,
        _plan(run),
        lambda plan: _stop(plan, "Zamek Grodno").update(minutes=18.0, minutes_origin="effort"),
    )
    assert _outcome(run, "stated_minutes_stand").outcome == "fail"

    def unresolve(plan):
        stop = _stop(plan, "Zamek Grodno")
        plan["unresolved_stops"].append({"candidate_id": stop["candidate_id"], "reason": "test"})

    _edit(run, _plan(run), unresolve)
    assert _outcome(run, "stated_minutes_stand").outcome == "pass"


def test_a_lock_dropped_by_a_later_request_with_no_release_fails(run):
    def drop(record):
        record["request"]["locked_decisions"] = []

    _add_version(
        run, "request-record", "input/request-record-v1.json", "input/request-record-v2.json", drop
    )

    outcome = _outcome(run, "lock_is_kept")

    assert outcome.outcome == "fail"
    assert "request-record-v2.json drops 'snack at Biedronka' with no release" in outcome.message


def test_a_lock_released_in_the_riders_words_is_kept(run):
    def release(record):
        record["request"]["locked_decisions"] = []
        record["released"] = [{"line": LOCK_LINE, "words": "skip the snack"}]

    _add_version(
        run,
        "request-record",
        "input/request-record-v1.json",
        "input/request-record-v2.json",
        release,
    )

    assert _outcome(run, "lock_is_kept").outcome == "pass"


def test_a_lock_no_stop_answers_fails(run):
    def unanswer(plan):
        stop = _stop(plan, "Biedronka")
        stop["candidate_id"] = None

    _edit(run, _plan(run), unanswer)

    outcome = _outcome(run, "lock_is_kept")
    assert outcome.outcome == "fail"
    assert "no stop answers the lock" in outcome.message


def test_a_pinned_night_is_kept_only_where_its_day_ends_in_it():
    """D-103: a pin read as day 1's end is kept by day 1 ending inside its area.

    The multi-day scenario grades a run whose pins hold; this is the break.
    """
    pin = {
        "reading": {"day": 1, "line": "Day 1 ends in Szczawnica"},
        "outcome": {"resolution": "area", "area": {"from_km": 58.0, "to_km": 62.0}},
    }
    at = {**pin, "outcome": {"resolution": "position", "at_km": 61.0}}

    assert grade._pin_kept(pin, {1: 61.0, 2: 133.0, 3: 180.9})
    assert not grade._pin_kept(pin, {1: 50.0, 2: 133.0, 3: 180.9})
    assert grade._pin_kept(at, {1: 61.8, 2: 180.9})
    assert not grade._pin_kept(at, {1: 63.0, 2: 180.9})
    # The last day ends at the route's end, never at a night.
    assert not grade._pin_kept(pin, {1: 61.0})


def test_an_after_ride_item_on_its_day_is_no_pinned_night(run):
    """A stop line read with a day and a day part is a stop on that day, not a day's end.

    The run's one day is its last: an after-ride item there was graded as a pin
    no day ends at («1 h in Kraków old town after the ride on day 3», 12-23).
    """
    path = grade.Run(run).newest("stop-candidates")["path"]

    def after_ride(document):
        stop = next(c for c in document["candidates"] if c["reading"].get("line") == STOP_LINE)
        stop["reading"].update(day=1, day_part="after_ride")

    _edit(run, path, after_ride)

    assert _outcome(run, "lock_is_kept").outcome == "pass"


def test_a_breached_hard_limit_the_verdict_passes_fails(run):
    _edit(run, _plan(run), lambda plan: plan["request"]["limits"].update(max_distance_km=50.0))

    outcome = _outcome(run, "hard_limit_met_or_reported")

    assert outcome.outcome == "fail"
    assert "max_distance_km 64.651 km > 50 km" in outcome.message


def test_a_breached_hard_limit_the_verdict_fails_is_reported(run):
    _edit(
        run, _plan(run), lambda plan: plan["request"]["limits"].update(max_finish_time="10:00:00")
    )

    def failed(validation):
        check = next(c for c in validation["checks"] if c["check"] == "hard_limits_respected")
        check["outcome"] = "fail"

    _edit(run, _validation(run), failed)

    outcome = _outcome(run, "hard_limit_met_or_reported")
    assert outcome.outcome == "pass"
    assert outcome.message.startswith("Reported by the verdict (fail)")


def test_an_unknown_figure_against_a_hard_limit_must_not_pass(run):
    def unknown(plan):
        plan["request"]["limits"]["max_ascent_m"] = 500.0
        plan["days"][0]["ascent_m"] = None

    _edit(run, _plan(run), unknown)

    assert _outcome(run, "hard_limit_met_or_reported").outcome == "fail"


def test_a_source_the_run_does_not_hold_fails(run):
    _edit(
        run, _plan(run), lambda plan: _stop(plan, "Zamek Grodno")["source_ids"].append("web-gone-1")
    )

    outcome = _outcome(run, "ids_resolve")

    assert outcome.outcome == "fail"
    assert "the plan cites web-gone-1" in outcome.message


def _derive_from_nothing(run: Path) -> None:
    def gone(rows):
        (row,) = [r for r in rows if r["kind"] == "plan"]
        row["derived_from"].append("stages/selection-v9.json")

    _edit_rows(run, gone)


def test_a_row_deriving_from_a_missing_document_fails(run):
    _derive_from_nothing(run)

    outcome = _outcome(run, "ids_resolve")

    assert outcome.outcome == "fail"
    assert "plans/plan-v1.json derives from stages/selection-v9.json" in outcome.message


def test_a_failed_category_read_as_zero_fails(run):
    _edit(
        run,
        "places/places-001.json",
        lambda pass_: pass_["categories"]["supplies"].update(status="failed", found=0),
    )

    outcome = _outcome(run, "unknown_is_not_zero")

    assert outcome.outcome == "fail"
    assert "supplies is failed with found 0" in outcome.message


def test_a_failed_category_counted_in_a_bin_fails_and_absent_from_it_passes(run):
    def failed(table):
        table["categories"]["supplies"].update(status="failed", found=None)

    _edit(run, "places/route-bins-001.json", failed)
    assert "counts supplies" in _outcome(run, "unknown_is_not_zero").message

    def absent(table):
        for row in table["bins"]:
            row["counts"].pop("supplies")

    _edit(run, "places/route-bins-001.json", absent)
    assert _outcome(run, "unknown_is_not_zero").outcome == "pass"


def test_an_export_of_an_earlier_plan_fails(run):
    _add_version(
        run, "plan", "plans/plan-v1.json", "plans/plan-v2.json", lambda plan: plan.update(version=2)
    )

    outcome = _outcome(run, "export_is_of_the_accepted_plan")

    assert outcome.outcome == "fail"
    assert "is of plans/plan-v1.json, the newest plan plans/plan-v2.json" in outcome.message


def test_an_export_cut_elsewhere_than_the_plan_fails(run):
    _edit(run, "exports/exports-001.json", lambda e: e["days"][0].update(requested_end_km=40.0))

    assert _outcome(run, "export_is_of_the_accepted_plan").outcome == "fail"


def test_a_verdict_that_passes_a_plan_whose_pass_lost_a_category_fails(run):
    _edit(
        run,
        "places/places-001.json",
        lambda pass_: pass_["categories"]["supplies"].update(status="failed", found=None),
    )
    _edit(run, _validation(run), lambda validation: validation.update(status="pass"))

    outcome = _outcome(run, "less_evidence_never_improves_the_verdict")

    assert outcome.outcome == "fail"
    assert "supplies failed" in outcome.message and "at least warn" in outcome.message


def test_a_category_a_later_pass_retried_is_not_lost(run):
    """A smoke run: Overpass failed categories in three passes, and the fourth,
    derived from them, held every one; the plan's evidence was whole."""
    _edit(
        run,
        "places/places-001.json",
        lambda pass_: pass_["categories"]["supplies"].update(status="failed", found=None),
    )
    shutil.copy(run / "places" / "places-001.json", run / "places" / "places-002.json")
    _edit(
        run,
        "places/places-002.json",
        lambda pass_: pass_["categories"]["supplies"].update(status="ok", found=1),
    )

    def retried(rows):
        for row in rows:
            inputs = row.get("derived_from") or []
            row["derived_from"] = [
                "places/places-002.json" if p == "places/places-001.json" else p for p in inputs
            ]
        rows.append(
            {
                "path": "places/places-002.json",
                "kind": "places",
                "number": 2,
                "discriminator": None,
                "derived_from": ["places/places-001.json"],
            }
        )

    _edit_rows(run, retried)
    _edit(run, _validation(run), lambda validation: validation.update(status="pass"))

    outcome = _outcome(run, "less_evidence_never_improves_the_verdict")

    assert outcome.outcome == "pass", outcome.message


def test_an_unanswered_research_topic_caps_the_verdict_at_fail(run):
    research = {"version": 1, "day": 1, "topics": [{"name": "Sights", "worker": "research-sights"}]}
    (run / "workers").mkdir(exist_ok=True)
    (run / "workers" / "research-plan-001.json").write_text(json.dumps(research))

    def row(rows):
        rows.append(
            {
                "path": "workers/research-plan-001.json",
                "kind": "research-plan",
                "number": 1,
                "discriminator": None,
                "derived_from": ["places/places-001.json"],
            }
        )

    _edit_rows(run, row)

    outcome = _outcome(run, "less_evidence_never_improves_the_verdict")
    assert outcome.outcome == "fail"  # the built plan's verdict is warn
    assert "research-sights has no result" in outcome.message


@pytest.mark.parametrize(
    ("second", "owed"),
    [([12], ["001", "002"]), ([11, 12], ["002"])],
)
def test_a_later_plan_of_the_day_replaces_a_brief_only_listing_its_place_again(run, second, owed):
    """D-71: plan 2 on other places adds to day 1, so plan 1's brief is owed too."""
    (run / "workers").mkdir(exist_ok=True)
    for number, ids in (("001", [11]), ("002", second)):
        topic = {
            "name": "Sights",
            "worker": "research-sights",
            "candidates": [{"osm_type": "node", "osm_id": i} for i in ids],
        }
        research = {"version": int(number), "day": 1, "topics": [topic]}
        (run / "workers" / f"research-plan-{number}.json").write_text(json.dumps(research))

    def rows(table):
        table.extend(
            {
                "path": f"workers/research-plan-{number}.json",
                "kind": "research-plan",
                "number": int(number),
                "discriminator": None,
                "derived_from": ["places/places-001.json"],
            }
            for number in ("001", "002")
        )

    _edit_rows(run, rows)

    outcome = _outcome(run, "less_evidence_never_improves_the_verdict")
    named = [n for n in ("001", "002") if f"research-plan-{n}.json" in outcome.message]
    assert outcome.outcome == "fail" and named == owed, outcome.message


def test_ten_km_with_nothing_in_any_category_fails_unless_a_category_failed(run):
    def truncated(table):
        for row in table["bins"][-10:]:
            row["counts"] = {name: 0 for name in row["counts"]}

    _edit(run, "places/route-bins-001.json", truncated)
    outcome = _outcome(run, "no_empty_stretch_unreported")
    assert outcome.outcome == "fail"
    assert "km 55-64.651" in outcome.message

    _edit(
        run,
        "places/route-bins-001.json",
        lambda table: table["categories"]["food"].update(status="failed"),
    )
    assert _outcome(run, "no_empty_stretch_unreported").outcome == "pass"


def test_four_empty_km_are_not_a_stretch(run):
    def four(table):
        for row in table["bins"][30:34]:
            row["counts"] = {name: 0 for name in row["counts"]}
        for row in (table["bins"][29], table["bins"][34]):
            row["counts"]["food"] = 1

    _edit(run, "places/route-bins-001.json", four)

    assert _outcome(run, "no_empty_stretch_unreported").outcome == "pass"


# --- the rider's turn: the dialogue is a record ----------------------------------------

RUN = "20261121T100200Z-single-day"


def _at(minute: int) -> str:
    return f"2026-11-21T10:{minute:02d}:00+00:00"


def _closed(
    directory: Path,
    saves: list[tuple[int, int]],
    rows: list[tuple[int, str]] | None,
    beside: bool = False,
) -> Path:
    """A complete run with ``save-plan`` calls (minute, exit code) and dialogue rows (minute, role)."""
    directory.mkdir(parents=True)
    manifest = {"run_id": directory.name, "status": "complete"}
    (directory / "manifest.json").write_text(json.dumps(manifest))
    events = [
        {"kind": "tool_call", "command": "save-plan", "exit_code": code, "ts": _at(minute)}
        for minute, code in saves
    ] + [{"kind": "run_closed", "ts": _at(30)}]
    (directory / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))
    if rows is not None:
        out = (
            directory.parent / f"{directory.name}-dialogue.jsonl"
            if beside
            else directory / "dialogue.jsonl"
        )
        body = [{"ts": _at(minute), "role": role, "text": "words"} for minute, role in rows]
        out.write_text("".join(json.dumps(row) + "\n" for row in body))
    return directory


def test_a_rider_row_after_the_last_saved_plan_passes(tmp_path):
    run = _closed(tmp_path / RUN, [(4, 0)], [(1, "rider"), (5, "planner"), (6, "rider")])

    assert _outcome(run, "rider_turn_after_last_save", "trial").outcome == "pass"


def test_no_rider_row_after_the_last_saved_plan_fails_a_trial_and_warns_a_driven_run(tmp_path):
    # A refused save is no plan the rider was to see.
    run = _closed(
        tmp_path / RUN, [(4, 0), (9, 0), (10, 1)], [(1, "rider"), (5, "rider"), (9, "planner")]
    )

    assert _outcome(run, "rider_turn_after_last_save", "trial").outcome == "fail"
    assert _outcome(run, "rider_turn_after_last_save", "driven").outcome == "warn"


def test_a_missing_dialogue_fails_a_trial_and_warns_a_driven_run(tmp_path):
    run = _closed(tmp_path / RUN, [(4, 0)], None)

    assert _outcome(run, "rider_turn_after_last_save", "trial").outcome == "fail"
    assert _outcome(run, "rider_turn_after_last_save", "driven").outcome == "warn"


def test_a_dialogue_beside_the_closed_run_or_named_is_read(tmp_path):
    run = _closed(tmp_path / RUN, [(4, 0)], [(6, "rider")], beside=True)
    assert _outcome(run, "rider_turn_after_last_save", "trial").outcome == "pass"

    runner = tmp_path / "trial-dialogue.jsonl"
    runner.write_text(json.dumps({"ts": _at(3), "role": "rider", "text": "before the plan"}) + "\n")
    named = grade.PROPERTIES["rider_turn_after_last_save"](grade.Run(run, runner), "trial")
    assert named.outcome == "fail"


def test_an_open_or_abandoned_run_needs_no_turn(tmp_path, built):
    assert _outcome(built, "rider_turn_after_last_save", "trial").outcome == "skip"
    run = _closed(tmp_path / RUN, [(4, 0)], None)
    _edit(run, "manifest.json", lambda manifest: manifest.update(status="abandoned"))
    assert _outcome(run, "rider_turn_after_last_save", "trial").outcome == "skip"


RECORDED = sorted((FIXTURES / "dialogues").glob("*.json"))


@pytest.mark.parametrize("fixture", RECORDED, ids=[path.stem for path in RECORDED])
def test_of_the_three_recorded_closes_only_run_2_has_no_rider_turn(tmp_path, fixture):
    data = json.loads(fixture.read_text(encoding="utf-8"))
    run = tmp_path / data["run_id"]
    run.mkdir()
    (run / "manifest.json").write_text(json.dumps({"status": "complete"}))
    (run / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in data["events"]))
    (run / "dialogue.jsonl").write_text("".join(json.dumps(row) + "\n" for row in data["rows"]))

    outcome = _outcome(run, "rider_turn_after_last_save", "driven")

    no_turn = fixture.stem == "20261121T184954Z-single-day-alt"
    assert outcome.outcome == ("warn" if no_turn else "pass")


# --- the scenario --------------------------------------------------------------------


def _scenario(tmp_path: Path, **fields) -> Path:
    body = {"format": 1, "id": "built", "level": "L1", "record": "driven", **fields}
    return Path(_write(tmp_path / "scenario.json", body))


def test_a_scenario_holds_its_expectations_and_labels(tmp_path):
    labels = [{"id": "S-10", "label": "short historic stops offered", "measures": "judgement"}]
    scenario = grade.load_scenario(_scenario(tmp_path, labels=labels))

    trials = [{"S-10": True}, {"S-10": False}, {"S-10": None}, {"S-10": True}]
    assert grade.labels_k_of_n(scenario, trials) == {"S-10": "2 of 3"}


@pytest.mark.parametrize(
    ("fields", "problem"),
    [
        ({"level": "L9"}, "level L9"),
        ({"record": "replay"}, "record replay"),
        ({"surprise": 1}, "surprise is not a scenario key"),
        ({"expect": {"no_such": {"fails": "bug"}}}, "no_such, which is no property"),
        ({"expect": {"ids_resolve": "fails"}}, "expect.ids_resolve"),
        ({"labels": [{"id": "S-1"}]}, "a label is not"),
    ],
)
def test_a_malformed_scenario_is_refused_naming_what_is_wrong(tmp_path, fields, problem):
    with pytest.raises(ValueError, match=problem):
        grade.load_scenario(_scenario(tmp_path, **fields))


def test_an_expected_failure_is_strict(run, tmp_path):
    expect = {"expect": {"ids_resolve": {"fails": "T-0, a test bug"}}}
    scenario = grade.load_scenario(_scenario(tmp_path, **expect))

    passing = {o.property: o.outcome for o in grade.grade(run, scenario=scenario)}
    assert passing["ids_resolve"] == "fail"  # expected to fail, and it passed

    _derive_from_nothing(run)
    failing = {o.property: o for o in grade.grade(run, scenario=scenario)}
    assert failing["ids_resolve"].outcome == "xfail"
    assert "T-0, a test bug" in failing["ids_resolve"].message


def test_the_command_exits_3_on_a_failed_property_and_1_on_no_run(run, tmp_path, capsys):
    assert grade.main([str(run)]) == grade.EXIT_OK
    _edit(run, _plan(run), lambda plan: _stop(plan, "Zamek Grodno").update(minutes=10.0))
    assert grade.main([str(run), "--json"]) == grade.EXIT_PROPERTY_FAILED
    rows = [
        json.loads(line) for line in capsys.readouterr().out.splitlines() if line.startswith("{")
    ]
    assert {"property": "stated_minutes_stand", "outcome": "fail"}.items() <= next(
        r for r in rows if r["property"] == "stated_minutes_stand"
    ).items()
    assert grade.main([str(tmp_path / "nowhere")]) == grade.EXIT_FAILED


def _source_minutes(plan):
    _stop(plan, "Zamek Grodno").update(minutes_origin="source", source_ids=["research-1"])


def _merged(run: Path, source_ids: list[str], value: object) -> None:
    claim = {"status": "confirmed", "source_ids": source_ids, "value": value}
    merged = {"candidates": [{"name": "Zamek Grodno", "claims": {"visit_minutes": claim}}]}
    (run / "workers").mkdir(exist_ok=True)
    (run / "workers" / "merged-candidates-v1.json").write_text(json.dumps(merged))

    def row(rows):
        rows.append(
            {
                "path": "workers/merged-candidates-v1.json",
                "kind": "merged-candidates",
                "number": 1,
                "discriminator": None,
                "derived_from": [],
            }
        )

    _edit_rows(run, row)


def test_no_stop_at_a_source_minutes_is_skipped(run):
    assert _outcome(run, "source_minutes_cite_a_finding").outcome == "skip"


def test_a_source_minutes_stop_with_no_finding_fails(run):
    _edit(run, "plans/plan-v1.json", _source_minutes)
    outcome = _outcome(run, "source_minutes_cite_a_finding")
    assert outcome.outcome == "fail"
    assert "Zamek Grodno" in outcome.message


def test_a_finding_with_no_value_does_not_count(run):
    _edit(run, "plans/plan-v1.json", _source_minutes)
    _merged(run, ["research-1"], None)
    assert _outcome(run, "source_minutes_cite_a_finding").outcome == "fail"


def test_a_source_minutes_stop_citing_a_finding_passes(run):
    _edit(run, "plans/plan-v1.json", _source_minutes)
    _merged(run, ["research-1"], 20)
    assert _outcome(run, "source_minutes_cite_a_finding").outcome == "pass"


def test_a_place_inside_a_stop_no_pass_holds_fails(run):
    def inside(plan):
        _stop(plan, "Zamek Grodno")["places"] = [{"ref": "way/999999999", "called": "Ruins"}]

    _edit(run, _plan(run), inside)

    outcome = _outcome(run, "ids_resolve")

    assert outcome.outcome == "fail"
    assert "'Zamek Grodno' lists way/999999999" in outcome.message
