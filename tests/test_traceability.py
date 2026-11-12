"""A figure reaching the §9 report comes from an artifact this run holds.

The slice's traceability criterion, checked where it is a property of the
documents rather than of a planning run: the report header names a plan
version, that plan's manifest row names the documents it was built from, each
of those names the documents behind it, and every row carries the parameters of
the call that wrote it. So a published figure can be re-derived from the
artifact its row names, and a whole-run replay would prove nothing the chain
does not already hold (7d-8: no run is migrated, and this is why the fixture
run is built through the helper rather than taken from `runs/`).
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import pytest
from cli_helpers import _found, _record_request, _run, _searched_run, _write

from gpx_to_trip.models import Plan, RunManifest, TripRequest
from gpx_to_trip.result import EXIT_OK
from gpx_to_trip.stops import arrival_times


def _rows(run: str) -> dict[str, dict]:
    """The manifest's document rows, by path, as a reader of the run reads them."""
    manifest = RunManifest.model_validate_json(
        (Path(run) / "manifest.json").read_text(encoding="utf-8")
    )
    return {row.path: row.model_dump(mode="json") for row in manifest.documents}


def _document(run: str, relative: str) -> dict:
    return json.loads((Path(run) / relative).read_text(encoding="utf-8"))


@pytest.fixture
def planned_run(capsys, tmp_path, single_day_gpx) -> str:
    """A fixture run carried as far as a report, every document written by a tool."""
    run = _searched_run(
        capsys,
        tmp_path,
        single_day_gpx,
        [
            _found("Dom pod twierdza", 21.887, offset_m=170.0),
            _found(
                "Fort Ostrog",
                30.0,
                offset_m=180.0,
                category="attraction",
                osm_id=77,
                tags={"tourism": "attraction", "name": "Fort Ostrog"},
            ),
        ],
        {"food": 1200.0, "attraction": 2500.0},
    )
    _, schedule = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--gpx",
        str(single_day_gpx),
        "--run",
        run,
    )
    assert schedule["status"] in ("ok", "warning")
    _, matched = _run(capsys, "match-stops", schedule["data"]["artifact"], "--run", run)
    _, assembled = _run(
        capsys,
        "assemble-day",
        schedule["data"]["artifact"],
        "--stops",
        matched["data"]["artifact"],
        "--run",
        run,
    )
    plan = Plan(
        title="One day",
        request=TripRequest(
            title="One day", track=str(single_day_gpx), default_start_time=dt.time(9, 0)
        ),
    ).model_dump(mode="json")
    plan.pop("days")
    _record_request(run, plan)
    code, _ = _run(
        capsys,
        "save-plan",
        _write(Path(run) / "plans" / "draft.json", plan),
        "--day",
        assembled["data"]["path"],
        "--run",
        run,
    )
    assert code == EXIT_OK
    code, _ = _run(capsys, "save-report", "--run", run)
    assert code == EXIT_OK
    return run


def test_the_report_names_the_plan_and_the_plan_names_what_it_was_built_from(planned_run):
    """The chain a reader walks, with nothing known outside the run."""
    report = (Path(planned_run) / "report-v1.md").read_text(encoding="utf-8")
    rows = _rows(planned_run)

    # The report says which plan version it is about, and the row agrees.
    assert "Plan version: 1 (`plans/plan-v1.json`)" in report
    assert rows["report-v1.md"]["derived_from"] == ["plans/plan-v1.json"]

    # plan -> day -> the schedule and the match behind it.
    built_from = rows["plans/plan-v1.json"]["derived_from"]
    assert built_from == ["input/request-record-v1.json", "plans/day-1-v1.json"]
    day_sources = rows["plans/day-1-v1.json"]["derived_from"]
    assert day_sources == ["plans/schedule-day-1-001.json", "plans/stops-day-1-001.json"]
    # and the match names the discovery pass it matched against.
    assert rows["plans/stops-day-1-001.json"]["derived_from"] == ["places/places-001.json"]
    # Every document in the chain exists where its row says it does.
    for path in ["report-v1.md", *built_from, *day_sources, "places/places-001.json"]:
        assert (Path(planned_run) / path).is_file(), path


def test_a_published_distance_re_derives_from_the_artifact_its_row_names(planned_run):
    """The day's distance in the plan is the schedule's own, not a retyped figure."""
    rows = _rows(planned_run)
    plan = _document(planned_run, "plans/plan-v1.json")
    day = plan["days"][0]

    schedule_path = rows["plans/day-1-v1.json"]["derived_from"][0]
    schedule = _document(planned_run, schedule_path)

    assert day["distance_km"] == pytest.approx(schedule["distance_km"])
    assert day["end_km"] == pytest.approx(schedule["span"]["track_length_km"], abs=0.05)


def test_a_published_arrival_re_derives_from_the_match_its_row_names(planned_run):
    """P3's figure, re-derived from the document the row names rather than by hand.

    Pass 2 published an arrival estimated by re-running `evaluate-day` on a
    sub-span, and the run could not show where the figure came from. Here the
    same arithmetic is run over the artifact the day's row names, and it
    reproduces what the plan published.
    """
    rows = _rows(planned_run)
    plan = _document(planned_run, "plans/plan-v1.json")
    # By position, not by name: two breaks can legitimately share a name, and a
    # figure matched by name would be the hand-reading this check replaces.
    published = [stop.get("arrival") for stop in plan["days"][0]["stops"]]
    assert any(published), "the plan published no arrival to re-derive"

    match_path = rows["plans/day-1-v1.json"]["derived_from"][1]
    matched = _document(planned_run, match_path)
    re_derived = arrival_times(matched)

    assert [stop.get("name") for stop in matched["stops"]] == [
        stop.get("name") for stop in plan["days"][0]["stops"]
    ]
    for index, arrival in enumerate(published):
        if arrival is None:
            continue
        assert re_derived[index].strftime("%H:%M") == arrival


def test_every_row_in_the_chain_says_which_call_wrote_it(planned_run):
    """7d-1's price: with the parameters out of the name, the row carries them."""
    rows = _rows(planned_run)

    schedule = rows["plans/schedule-day-1-001.json"]
    assert schedule["numbering"] == "call"
    assert schedule["parameters"]["start_time"] == "09:00"
    match = rows["plans/stops-day-1-001.json"]
    assert match["parameters"]["reach_budget_m"] == pytest.approx(1000.0)
    plan = rows["plans/plan-v1.json"]
    assert plan["numbering"] == "version"
    assert plan["number"] == 1
    # And each row says when it was written, so the order is readable without
    # trusting a filesystem timestamp.
    assert len({row["written_at"] for row in rows.values()}) >= 2
