"""A two-day run up to its first chosen variant, and drafts of ``apply-change`` for it."""

from __future__ import annotations

from pathlib import Path

from gpx_to_trip.models.stages import StageSelection
from gpx_to_trip.models.stop_candidates import StopReadings
from gpx_to_trip.models.stops import candidate_id
from gpx_to_trip.runs import Run, open_run
from gpx_to_trip.steps.request import save_request
from gpx_to_trip.steps.stages import propose_stages, select_variant
from gpx_to_trip.steps.stops import resolve_readings
from gpx_to_trip.types.result import EXIT_OK
from helpers.cli_helpers import _bins, _found, _searched_run

CASTLE = "Castle, 10 min"
NIGHT, OTHER_NIGHT = "Day 1 ends at km 60", "Day 1 ends at km 80"
MUSEUM = "Museum, 20 min"
PLACES = [
    _found("Hotel 59", 59.5, offset_m=150.0, category="overnight", osm_id=60),
    _found("Hotel 79", 79.5, offset_m=150.0, category="overnight", osm_id=80),
    _found("Castle", 30.0, category="attraction", osm_id=1),
    _found("Museum", 20.0, category="attraction", osm_id=2),
    _found("Shop", 40.0, category="attraction", osm_id=3),
    _found("Shop", 41.0, category="attraction", osm_id=4),
]
SEARCHED = {"overnight": 4000.0, "attraction": 400.0}


def _record(pinned: bool) -> dict:
    return {
        "request": {
            "title": "Test",
            "track": "example/multi-day.gpx",
            "days": 2,
            "default_start_time": "09:00",
            "rider": {"avg_speed_kmh": 20.0},
            "limits": {"max_distance_km": 90.0},
            "mandatory_stops": [MUSEUM],
            "locked_decisions": [NIGHT] if pinned else [],
        },
        "stated": {
            "days": "two days",
            "default_start_time": "at nine",
            "rider.avg_speed_kmh": "20 km/h",
            "limits.max_distance_km": "90 at most",
        },
        "quotes": {
            "mandatory_stops": {MUSEUM: ["the museum, 20 minutes"]},
            **({"locked_decisions": {NIGHT: ["the first night at km 60"]}} if pinned else {}),
        },
        "source": "conversation",
    }


def _discovered(run: Run) -> None:
    """A second pass over the same places, with its table, as discovery run again leaves."""
    first = run.latest_document("places")
    again = run.write_document(
        "places", run.read_json(first["path"]), directory="places", parameters={"again": True}
    )
    _table(run, again.relative)


def _table(run: Run, places: str) -> None:
    run.write_document(
        "route-bins",
        {"bin_km": 1.0, "bins": _bins(120, {59: 3, 79: 3})},
        directory="places",
        derived_from=[places],
    )


def _pin(line: str, km: float) -> dict:
    return {"field": "locked_decisions", "line": line, "at_km": km, "day": 1}


def saved_run(capsys, folder: Path, gpx, pinned: bool = True) -> Run:
    """Discovery answered and the first request saved, nothing read or proposed."""
    run = open_run(_searched_run(capsys, folder, gpx, PLACES, SEARCHED))
    _table(run, run.latest_document("places")["path"])
    assert save_request(run, _record(pinned), draft="record.json").exit_code == EXIT_OK
    return run


def started_run(capsys, folder: Path, gpx, pinned: bool = True) -> Run:
    run = saved_run(capsys, folder, gpx, pinned)
    readings = [
        {
            "candidate_id": candidate_id("mandatory_stops", MUSEUM),
            "name": "Museum",
            "kind": "attraction",
            "minutes": 20,
        }
    ]
    if pinned:
        readings.append(
            {"candidate_id": candidate_id("locked_decisions", NIGHT), "at_km": 60, "day": 1}
        )
    drafts = StopReadings.model_validate({"readings": readings})
    assert resolve_readings(run, drafts, draft="r.json").exit_code == EXIT_OK
    assert propose_stages(run).data
    return run


def chosen_run(capsys, folder: Path, gpx) -> Run:
    """Two days, the night pinned, the first proposal's variant chosen."""
    run = started_run(capsys, folder, gpx)
    first = StageSelection(
        variant_id="2d", reason="The even split.", alternatives={"2d-area-based": "None."}
    )
    assert select_variant(run, first, draft="selection.json").exit_code == EXIT_OK
    return run


def _adds(*lines: str, **request) -> dict:
    return {
        "request": {"mandatory_stops": [MUSEUM, *lines], **request},
        "quotes": {"mandatory_stops": {line: [f"add {line}"] for line in lines}},
    }


def _reads(line: str, name: str, **parts) -> dict:
    return {"field": "mandatory_stops", "line": line, "name": name, "kind": "attraction", **parts}


PARTS = {
    "amendment": _adds(CASTLE),
    "readings": [_reads(CASTLE, "Castle", minutes=10)],
    "settled": [{"field": "mandatory_stops", "line": MUSEUM, "position": 21}],
    "selection": {"variant_id": "2d", "reason": "Chosen again."},
    "rank_days": [1],
}
