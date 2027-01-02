"""Helpers shared by the command line interface tests.

Every subcommand is exercised through ``main`` and asserted on the response
envelope, so the call, the issue codes and a run to record into are needed by
each of the test modules rather than by one.
"""

from __future__ import annotations

import json
from datetime import time
from pathlib import Path

import pytest

from gpx_to_trip.cli import main
from gpx_to_trip.models.plan import DayPlan, OvernightArea, Plan
from gpx_to_trip.models.request import DailyLimits, TripRequest
from gpx_to_trip.models.request_record import RequestRecord
from gpx_to_trip.models.sources import Source
from gpx_to_trip.models.stops import candidate_id
from gpx_to_trip.runs import open_run

MINIMAL_GPX = (
    '<?xml version="1.0"?>'
    '<gpx version="1.1" creator="test" xmlns="http://www.topografix.com/GPX/1/1">'
    "<trk><name>Stub</name><trkseg>"
    '<trkpt lat="50.0" lon="16.0"><ele>100</ele></trkpt>'
    '<trkpt lat="50.1" lon="16.0"><ele>110</ele></trkpt>'
    "</trkseg></trk></gpx>"
)


def _run(capsys, *argv: str) -> tuple[int, dict]:
    """Call the CLI and return its exit code and the parsed envelope, its data whole.

    A command's tests read what it computed; the short view printed by default
    is tested on its own (test_cli_short.py).
    """
    code = main(list(argv), full=True)
    return code, json.loads(capsys.readouterr().out)


def _run_exiting(capsys, *argv: str) -> tuple[int, dict]:
    """Call the CLI for a path that raises SystemExit, such as an argparse error."""
    with pytest.raises(SystemExit) as excinfo:
        main(list(argv), full=True)
    return excinfo.value.code, json.loads(capsys.readouterr().out)


def _issue_codes(envelope: dict) -> set[str]:
    return {issue["code"] for issue in envelope["issues"]}


def _issue(envelope: dict, code: str) -> dict:
    return next(issue for issue in envelope["issues"] if issue["code"] == code)


def _sound_plan() -> Plan:
    return Plan(
        title="Test",
        request=TripRequest(
            title="Test",
            track="example/multi-day.gpx",
            default_start_time=time(9, 0),
            limits=DailyLimits(max_distance_km=90.0),
        ),
        days=[
            DayPlan(
                day=1,
                start_time=time(9, 0),
                start_km=0,
                end_km=60,
                distance_km=60,
                ascent_m=300,
                overnight=OvernightArea(area="Nowy Sacz area", source_ids=["s1"]),
            )
        ],
        sources=[Source(id="s1", title="Regional tourism board")],
        assumptions=["Riding times are estimates."],
    )


def _new_run(capsys, tmp_path, *extra: str) -> str:
    """Create a run and return its path."""
    _, envelope = _run(capsys, "new-run", "--slug", "test", "--runs-dir", str(tmp_path), *extra)
    return envelope["data"]["path"]


def _events(run_path: str) -> list[dict]:
    lines = (Path(run_path) / "events.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def _day_schedule(**overrides) -> dict:
    """An evaluate-day response whose stop time covers its two stops."""
    data = {
        "day": 1,
        "start_time": "09:00",
        "distance_km": 60.0,
        "ascent_m": 300.0,
        "riding_time_h": 4.0,
        "stop_time_h": 0.5,
        "buffer_h": 0.5,
        "total_time_h": 5.0,
        "finish_time": "14:00",
        "span": {"requested_from_km": 0.0, "requested_to_km": 60.0},
        "stops": [
            {"kind": "rest", "name": "Rest stop", "minutes": 20.0, "at_km": 20.0},
            {"kind": "rest", "name": "Second rest", "minutes": 10.0, "at_km": 40.0},
        ],
    }
    data.update(overrides)
    return {"status": "ok", "command": "evaluate-day", "data": data, "issues": []}


def _searched_run(capsys, tmp_path, gpx, places: list[dict], radius: dict[str, float]) -> str:
    """A run holding a places artifact, without going near the network."""
    run = _new_run(capsys, tmp_path)
    opened = open_run(run)
    # Written through the run's own helper, so the fixture holds the layout a
    # real pass writes: a numbered document with a manifest row, which is what
    # every consumer resolves against (D-43).
    pass_document = opened.write_document(
        "places",
        {
            "length_km": 64.65,
            "categories": {name: {"radius_m": value} for name, value in radius.items()},
            "places": places,
        },
        directory="places",
        parameters={"categories": ",".join(sorted(radius))},
    )
    # Full records, as find-places-along-route writes them: a citation handed
    # over by a brief resolves against this register (D-41), which an id on its
    # own could not support.
    opened.write_document(
        "sources",
        [
            {
                "id": f"osm-{name}-1",
                "title": f"OpenStreetMap {name} data near the route",
                "publisher": "OpenStreetMap contributors, via the Overpass API",
                "claim": f"{name} places, as mapped within {value:.0f} m of the track.",
                "tier": "crowd_sourced",
            }
            for name, value in radius.items()
        ],
        directory="places",
        derived_from=[pass_document.relative],
    )
    return run


def _found(name, at_km, offset_m=100.0, category="food", osm_id=1, tags=None) -> dict:
    return {
        "osm_type": "node",
        "osm_id": osm_id,
        "category": category,
        "name": name,
        "lat": 0.0,
        "lon": 0.0,
        "at_km": at_km,
        "offset_m": offset_m,
        "tags": tags or {},
    }


def _write(path: Path, document: dict) -> str:
    """Write a document and return its path, creating the directory it names.

    Tests put a call's inputs inside the run, since a document a tool writes is
    addressable there and one taken from outside it is refused (D-43), and a
    run's `plans/` exists only once a step has written into it.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document), encoding="utf-8")
    return str(path)


def _record_request(run: str, plan: str | Path | dict, source: str = "test") -> str:
    """Record the plan's request as the run's request record, and return its path.

    `save-plan` refuses a plan with no record to answer, or one whose request
    differs from it (D-56). A test about something else writes the record
    through the run's own helper, as `_searched_run` writes a pass, rather than
    driving `save-request`, whose review a fixture's bare request would fail.
    A second record of the same request needs another ``source``: an equal
    one is no new version (D-44).
    """
    document = plan if isinstance(plan, dict) else json.loads(Path(plan).read_text("utf-8"))
    record = RequestRecord(request=TripRequest.model_validate(document["request"]), source=source)
    written = open_run(run).write_revision(
        "request-record", record.model_dump(mode="json"), directory="input"
    )
    return str(written.path)


def _bins(length_km: int, overnight: dict[int, int]) -> list[dict]:
    return [
        {
            "from_km": float(km),
            "to_km": float(km + 1),
            "ascent_m": 5.0,
            "counts": {"overnight": overnight.get(km, 0)},
        }
        for km in range(length_km)
    ]


def _staged_run(
    capsys,
    tmp_path,
    single_day_gpx,
    length_km: int,
    overnight=None,
    extra=(),
    pins: dict[int, float] | None = None,
    assumed: dict[str, str] | None = None,
    **request,
):
    """A run with a pass, the route-bins table built from it, and a request record.

    What propose-stages reads, built through the run's helpers rather than a
    planning run (D-61). ``pins`` maps a day to the kilometre the rider pins
    its night at: a locked line each, read as a day's end by resolve-stops
    (D-103), so a split over more than one day is assessed in full. ``assumed``
    is the record's, for a value the planner supplied (D-42).
    """
    overnight = overnight or {}
    places = [
        _found(f"Hotel {km}", km + 0.5, offset_m=150.0, category="overnight", osm_id=km + 1)
        for km in overnight
    ] + list(extra)
    radius = {"overnight": 4000.0, **{place["category"]: 400.0 for place in extra}}
    run = _searched_run(capsys, tmp_path, single_day_gpx, places, radius)
    opened = open_run(run)
    pass_row = opened.latest_document("places")
    opened.write_document(
        "route-bins",
        {"bin_km": 1.0, "bins": _bins(length_km, overnight)},
        directory="places",
        derived_from=[pass_row["path"]],
    )
    trip = TripRequest(
        **{
            "title": "Test",
            "track": "t.gpx",
            "default_start_time": "09:00",
            "rider": {"avg_speed_kmh": 20.0},
            **request,
            "locked_decisions": [
                *request.get("locked_decisions", []),
                *(_pin_line(day, km) for day, km in (pins or {}).items()),
            ],
        }
    )
    opened.write_revision(
        "request-record",
        RequestRecord(request=trip, assumed=assumed or {}, source="test").model_dump(mode="json"),
        directory="input",
    )
    if pins:
        readings = tmp_path / "pin-readings.json"
        readings.write_text(
            json.dumps(
                {
                    "readings": [
                        {
                            "candidate_id": candidate_id("locked_decisions", _pin_line(day, km)),
                            "at_km": km,
                            "day": day,
                        }
                        for day, km in pins.items()
                    ]
                }
            ),
            encoding="utf-8",
        )
        code, envelope = _run(capsys, "resolve-stops", str(readings), "--run", run)
        assert code == 0, envelope
    return run


def _buffer_assumed(run: str, minutes: float) -> None:
    """The run's request again with the trip's buffer the planner's: a new version (D-74)."""
    opened = open_run(run)
    row = opened.latest_document("request-record")
    record = RequestRecord.model_validate_json((opened.path / row["path"]).read_text())
    limits = record.request.limits.model_copy(update={"buffer_minutes": minutes})
    again = record.model_copy(
        update={
            "request": record.request.model_copy(update={"limits": limits}),
            "assumed": {**record.assumed, "limits.buffer_minutes": "the planner's"},
        }
    )
    opened.write_revision("request-record", again.model_dump(mode="json"), directory="input")


def _pin_line(day: int, km: float) -> str:
    return f"Day {day} ends at km {km:g}"


def _selected(capsys, tmp_path, run: str, length_km: int = 65, **request) -> dict:
    """Stage a run holding a pass, and select its first variant; the selected day 1 back.

    rank-candidates ranks the selected day (D-88), so a run built by
    ``_searched_run`` gets what propose-stages reads -- a route-bins table and a
    single-day request record -- and a selection, through the commands
    themselves. Returns day 1 of the selected variant as the proposal holds it.
    """
    opened = open_run(run)
    pass_row = opened.latest_document("places")
    opened.write_document(
        "route-bins",
        {"bin_km": 1.0, "bins": _bins(length_km, {})},
        directory="places",
        derived_from=[pass_row["path"]],
    )
    trip = TripRequest(
        **{
            "title": "Test",
            "track": "t.gpx",
            "days": 1,
            "default_start_time": "09:00",
            "rider": {"avg_speed_kmh": 20.0},
            **request,
        }
    )
    opened.write_revision(
        "request-record",
        RequestRecord(request=trip, source="test").model_dump(mode="json"),
        directory="input",
    )
    code, proposed = _run(capsys, "propose-stages", "--run", run)
    assert code == 0, proposed
    variant = proposed["data"]["variants"][0]["variant_id"]
    draft = tmp_path / "selection.json"
    draft.write_text(json.dumps({"variant_id": variant, "reason": "The one split."}))
    code, selected = _run(capsys, "select-variant", str(draft), "--run", run)
    assert code == 0, selected
    stages = json.loads(Path(proposed["data"]["path"]).read_text("utf-8"))
    return next(v for v in stages["variants"] if v["variant_id"] == variant)["days"][0]


SUMMARY = json.dumps(
    {"title": "Zamek", "description": "ruined castle", "extract": "Zamek is a ruined castle."}
)
# A geosearch's answer, as the search service gives it (D-80).
GEOSEARCH = json.dumps(
    {"batchcomplete": "", "query": {"geosearch": [{"title": "Zamek w Żmigrodzie", "dist": 32.0}]}},
    ensure_ascii=False,
)


def _run_with_places(capsys, tmp_path) -> str:
    run = _searched_run(
        capsys,
        tmp_path,
        None,
        [
            _found(
                "Zamek",
                12.0,
                category="attraction",
                osm_id=11,
                tags={"historic": "castle", "wikipedia": "pl:Zamek"},
            ),
            _found("Pałac", 40.0, category="attraction", osm_id=12, tags={"historic": "manor"}),
            _found(
                "Krzyż", 20.0, category="attraction", osm_id=13, tags={"historic": "wayside_cross"}
            ),
            _found(None, 25.0, category="attraction", osm_id=14, tags={"tourism": "viewpoint"}),
            _found("Sklep", 30.0, category="food", osm_id=22),
        ],
        {"attraction": 2500.0, "food": 300.0},
    )
    _selected(capsys, tmp_path, run)
    return run
