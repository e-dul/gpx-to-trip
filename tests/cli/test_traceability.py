"""A figure reaching the §9 report comes from an artifact this run holds.

The slice's traceability criterion, checked where it is a property of the
documents rather than of a planning run: the report header names a plan
version, that plan's manifest row names the documents it was built from, each
of those names the documents behind it, and every row carries the parameters of
the call that wrote it. So a published figure can be re-derived from the
artifact its row names. The fixture run is built through the helper rather than
taken from `runs/` (D-48: no run is migrated); a recorded run's commands are
replayed from their own fixture in tests/scenarios/.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from helpers.cli_helpers import _found, _run, _staged_run

from gpx_to_trip.arrivals import DayClock
from gpx_to_trip.models.manifest import ManifestDocument
from gpx_to_trip.types.result import EXIT_OK


def _rows(run: str) -> dict[str, dict]:
    """The run's document rows, by path, each validated as a reader of the run reads it."""
    lines = (Path(run) / "documents.jsonl").read_text(encoding="utf-8").splitlines()
    rows = [ManifestDocument.model_validate_json(line) for line in lines]
    return {row.path: row.model_dump(mode="json") for row in rows}


def _document(run: str, relative: str) -> dict:
    return json.loads((Path(run) / relative).read_text(encoding="utf-8"))


@pytest.fixture
def planned_run(capsys, tmp_path, single_day_gpx) -> str:
    """A fixture run carried as far as a report, every document written by a tool.

    Through the chain that builds a plan (D-61): propose-stages,
    select-variant, save-plan from the selection, save-report.
    """
    run = _staged_run(
        capsys,
        tmp_path,
        single_day_gpx,
        60,
        extra=[
            _found("Dom pod twierdza", 40.3, offset_m=170.0),
            _found(
                "Fort Ostrog",
                30.0,
                offset_m=180.0,
                category="attraction",
                osm_id=77,
                tags={"tourism": "attraction", "name": "Fort Ostrog"},
            ),
        ],
    )
    code, proposed = _run(capsys, "propose-stages", "--run", run)
    assert code == EXIT_OK, proposed
    selection = tmp_path / "selection.json"
    selection.write_text(
        json.dumps(
            {
                "variant_id": proposed["data"]["variants"][0]["variant_id"],
                "reason": "The one split a single day has.",
            }
        )
    )
    code, selected = _run(capsys, "select-variant", str(selection), "--run", run)
    assert code == EXIT_OK, selected
    record = _document(run, "input/request-record-v1.json")
    draft = tmp_path / "plan.json"
    draft.write_text(json.dumps({"title": "One day", "request": record["request"]}))
    code, saved = _run(capsys, "save-plan", str(draft), "--run", run)
    assert code == EXIT_OK, saved
    code, reported = _run(capsys, "save-report", "--run", run)
    assert code == EXIT_OK, reported
    return run


def _variant_day(run: str) -> dict:
    """The proposal's day the plan's first day came from, read through the rows."""
    rows = _rows(run)
    selection_path = rows["plans/plan-v1.json"]["derived_from"][1]
    stages_path = rows[selection_path]["derived_from"][0]
    chosen = _document(run, selection_path)["variant_id"]
    proposal = _document(run, stages_path)
    (variant,) = [v for v in proposal["variants"] if v["variant_id"] == chosen]
    return variant["days"][0]


def test_the_report_names_the_plan_and_the_plan_names_what_it_was_built_from(planned_run):
    """The chain a reader walks, with nothing known outside the run."""
    report = (Path(planned_run) / "report/report-v1.md").read_text(encoding="utf-8")
    rows = _rows(planned_run)

    # The report says which plan version it is about, and the row agrees.
    assert "Plan version 1 (`plans/plan-v1.json`)" in report
    assert rows["report/report-v1.md"]["derived_from"] == [
        "plans/plan-v1.json",
        "report/report-v1.html",
    ]

    # plan -> selection -> proposal -> the pass and the table it was built on.
    built_from = rows["plans/plan-v1.json"]["derived_from"]
    assert built_from == ["input/request-record-v1.json", "stages/selection-v1.json"]
    assert rows["stages/selection-v1.json"]["derived_from"] == ["stages/stages-v1.json"]
    proposal_sources = rows["stages/stages-v1.json"]["derived_from"]
    assert proposal_sources == [
        "input/request-record-v1.json",
        "places/places-001.json",
        "places/route-bins-001.json",
    ]
    # Every document in the chain exists where its row says it does.
    for path in ["report/report-v1.md", *built_from, "stages/stages-v1.json", *proposal_sources]:
        assert (Path(planned_run) / path).is_file(), path


def test_a_published_distance_re_derives_from_the_artifact_its_row_names(planned_run):
    """The day's distance in the plan is the proposal's own, not a retyped figure."""
    day = _document(planned_run, "plans/plan-v1.json")["days"][0]
    proposed = _variant_day(planned_run)

    assert day["distance_km"] == pytest.approx(proposed["distance_km"])
    assert day["end_km"] == pytest.approx(proposed["end_km"])
    assert day["schedule"]["finish_time"] == proposed["schedule"]["finish_time"]


def test_a_published_arrival_re_derives_from_the_schedule_its_row_names(planned_run):
    """P3's figure, re-derived from the documents the rows name rather than by hand.

    Pass 2 published an arrival estimated by re-running a day on a sub-span, and
    the run could not show where the figure came from. Here the day's clock runs
    over the proposal's own schedule for the day and the stops as the plan
    holds them, in order, each counting what the ones before it took and half
    its own detour (D-86), and it reproduces every arrival the plan published
    for a rule-placed break.
    """
    plan = _document(planned_run, "plans/plan-v1.json")
    stops = plan["days"][0]["stops"]
    published = [
        stop["arrival"] for stop in stops if stop.get("arrival") and not stop.get("candidate_id")
    ]
    assert published, "the plan published no arrival to re-derive"

    schedule = _variant_day(planned_run)["schedule"]
    # The plan drops the riding mark (SCHEDULE_ONLY_STOP_FIELDS); the
    # schedule's breaks hold it, in the same order. No place was discovered
    # here, so each break is reached at its mark.
    marks = iter(stop["after_h"] for stop in schedule["stops"])
    clock = DayClock(schedule)
    re_derived = []
    for stop in stops:
        detour = stop.get("detour_min") or 0.0
        if stop.get("candidate_id"):
            clock.passed(detour_min=detour)
            continue
        at = clock.at(next(marks), detour / 2)
        if at is not None:
            re_derived.append(at.strftime("%H:%M"))
        clock.passed(stop.get("minutes") or 0.0, detour)

    # Within the minute: the plan holds each detour to a tenth and each
    # arrival truncated to the minute.
    def minutes(clock: str) -> int:
        return int(clock[:2]) * 60 + int(clock[3:])

    assert len(published) == len(re_derived)
    for shown, derived in zip(published, re_derived, strict=True):
        assert minutes(shown) == pytest.approx(minutes(derived), abs=1)


def test_every_row_in_the_chain_says_which_call_wrote_it(planned_run):
    """D-43's price: with the parameters out of the name, the row carries them."""
    rows = _rows(planned_run)

    for path in ("stages/stages-v1.json", "stages/selection-v1.json", "plans/plan-v1.json"):
        assert rows[path]["numbering"] == "version", path
        assert rows[path]["number"] == 1, path
        assert "parameters" in rows[path], path
    assert rows["stages/selection-v1.json"]["parameters"]["selection"].endswith("selection.json")
    # And each row says when it was written, so the order is readable without
    # trusting a filesystem timestamp.
    assert len({row["written_at"] for row in rows.values()}) >= 2


def test_the_plans_backups_are_the_proposals_and_the_report_lists_them(planned_run):
    """D-88: computed once, at placement, carried unchanged, listed by code."""
    day = _document(planned_run, "plans/plan-v1.json")["days"][0]
    proposed = _variant_day(planned_run)

    assert day["backups"] == proposed["backups"]
    # The guesthouse is the one service discovered, and the meal took it, so it
    # is the meal's and no stretch's backup.
    assert [s["placement"]["place_ref"] for s in day["stops"] if s["kind"] == "meal"] == ["node/1"]
    assert [(s["from_km"], s["to_km"], s["found"]) for s in day["backups"]] == [
        (0.0, 20.0, 0),
        (20.0, 40.3, 0),
        (40.3, 60.0, 0),
    ]
    report = (Path(planned_run) / "report/report-v1.md").read_text(encoding="utf-8")
    assert "## Backups between stops" in report
    assert "- Day 1, km 20.0–40.3: no food or supplies discovered." in report
