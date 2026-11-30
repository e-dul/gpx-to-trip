"""Tests for find-places-along-route and match-stops.

The Overpass responses are recorded fixtures, so the suite stays offline.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import urllib.error
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from helpers.cli_helpers import (
    _events,
    _found,
    _issue,
    _issue_codes,
    _new_run,
    _run,
    _run_exiting,
    _searched_run,
    _write,
)
from helpers.paths import FIXTURES, REPO_ROOT

from gpx_to_trip import overpass
from gpx_to_trip.geo import Point
from gpx_to_trip.gpx_io import load_track
from gpx_to_trip.models import (
    RequestRecord,
    Source,
    TripRequest,
    candidate_id,
)
from gpx_to_trip.overpass import DEFAULT_ENDPOINT, OverpassError
from gpx_to_trip.overpass_cache import FileCache
from gpx_to_trip.places import FIRST_PASS
from gpx_to_trip.result import EXIT_CHECKS_FAILED, EXIT_INPUT_ERROR, EXIT_OK
from gpx_to_trip.route import MAX_REPORTED_ITEMS
from gpx_to_trip.runs import open_run

# --- find-places-along-route -------------------------------------------------


OVERPASS_FIXTURES = FIXTURES / "overpass"


def _fake_overpass(monkeypatch, bodies: dict[str, str] | None = None, fail: set | None = None):
    """Answer every query from a fixture instead of the network.

    Keyed by category, which the query text carries in its tag filter, so one
    stub serves a multi-category call.

    Replaces ``overpass.fetch`` rather than the cached wrapper the handler
    calls, so the cache itself runs for real in every one of these tests and
    the returned list counts the queries that actually reached the transport.
    """
    calls: list[str] = []
    fail = fail or set()
    defaults = {
        "water": (OVERPASS_FIXTURES / "water-1.json").read_text(encoding="utf-8"),
        "overnight": (OVERPASS_FIXTURES / "overnight-1.json").read_text(encoding="utf-8"),
    }
    bodies = {**defaults, **(bodies or {})}
    empty = (OVERPASS_FIXTURES / "empty.json").read_text(encoding="utf-8")

    def fake_fetch(endpoint, query, **kwargs):
        category = next(
            (name for name in ("water", "overnight") if _category_in(query, name)), "other"
        )
        calls.append(category)
        if category in fail:
            raise OverpassError("the server said no")
        body = bodies.get(category, empty)
        return json.loads(body), body

    monkeypatch.setattr("gpx_to_trip.overpass.fetch", fake_fetch)
    return calls


def _wanting(capsys, tmp_path, *categories: str, days: int | None = 1, slug: str = "test") -> str:
    """A run whose request asks discovery for ``categories`` beside the first pass.

    What is searched is the request's (D-84), so a test about
    water records a request naming it rather than passing a flag.
    """
    _, envelope = _run(capsys, "new-run", "--slug", slug, "--runs-dir", str(tmp_path))
    run = envelope["data"]["path"]
    _want(run, *categories, days=days)
    return run


def _want(run: str, *categories: str, days: int | None = 1) -> None:
    trip = TripRequest(
        title="Test",
        track="t.gpx",
        default_start_time="09:00",
        days=days,
        preferences={"extra_categories": list(categories)},
    )
    open_run(run).write_revision(
        "request-record",
        RequestRecord(request=trip, source="test").model_dump(mode="json"),
        directory="input",
    )


def _category_in(query: str, category: str) -> bool:
    markers = {"water": "drinking_water", "overnight": "guest_house"}
    return markers[category] in query


def test_find_places_summarises_what_is_near_the_route(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    _fake_overpass(monkeypatch)
    run = _wanting(capsys, tmp_path, "water", "overnight")

    code, envelope = _run(
        capsys,
        "find-places-along-route",
        str(multi_day_gpx),
        "--run",
        run,
    )

    assert code == EXIT_OK
    data = envelope["data"]
    # The first pass and what the request asked for; the rest not searched.
    statuses = {name: entry["status"] for name, entry in data["categories"].items()}
    assert {n for n, st in statuses.items() if st != "not_searched"} == {
        *FIRST_PASS,
        "water",
        "overnight",
    }
    assert statuses["toilets"] == "not_searched"
    assert data["categories"]["toilets"]["found"] is None
    assert data["categories"]["water"]["found"] == 2
    assert data["categories"]["water"]["radius_m"] == 400.0
    assert data["detail"]["count"] == 4
    # The place list itself is in the artifact, not the response.
    assert "places" not in data


def test_find_places_writes_its_evidence_into_the_run(capsys, tmp_path, multi_day_gpx, monkeypatch):
    """The query and the raw answer are kept, not only our parsing of them."""
    _fake_overpass(monkeypatch)
    run = _wanting(capsys, tmp_path, "water")
    _run(
        capsys,
        "find-places-along-route",
        str(multi_day_gpx),
        "--run",
        run,
    )

    directory = Path(run) / "places"
    assert (
        (directory / "query-water-1-001.overpassql")
        .read_text(encoding="utf-8")
        .startswith("[out:json]")
    )
    assert json.loads((directory / "raw-water-1-001.json").read_text(encoding="utf-8"))["elements"]

    detail = json.loads((directory / "places-001.json").read_text(encoding="utf-8"))
    assert detail["places"][0]["osm_id"] == 1001
    assert "not a detour distance" in detail["note"]

    sources = json.loads((directory / "sources-001.json").read_text(encoding="utf-8"))
    assert sources
    for source in sources:
        record = Source.model_validate(source)
        assert "OpenStreetMap" in record.publisher
        assert "Open Database License" in record.limitations
        # The tier is set by the tool, not left for a worker to assert.
        assert record.tier == "crowd_sourced"
        assert record.original_id is None


def _query_vertices(path: Path) -> int:
    """Distinct points the query searches around, however many filters use them."""
    text = path.read_text(encoding="utf-8")
    return len(set(re.findall(r"around:[0-9.]+,(-?[0-9.]+,-?[0-9.]+)\)", text)))


def test_each_category_is_queried_with_geometry_for_its_own_radius(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    """A four-kilometre search does not need the track followed to 300 m.

    The 177-vertex corridor that came of one spacing for every radius is the
    query a server is most likely to answer with nothing at all.
    """
    _fake_overpass(monkeypatch)
    run = _wanting(capsys, tmp_path, "water", "overnight")
    _, envelope = _run(
        capsys,
        "find-places-along-route",
        str(multi_day_gpx),
        "--run",
        run,
    )

    categories = envelope["data"]["categories"]
    # water is under the query floor: 1200 m sent, spaced by the 800 m margin (D-52).
    assert categories["water"]["vertex_spacing_m"] == pytest.approx(800.0)
    assert categories["water"]["query_radius_m"] == pytest.approx(1200.0)
    assert categories["water"]["radius_m"] == pytest.approx(400.0)
    assert categories["overnight"]["vertex_spacing_m"] == pytest.approx(3000.0)
    assert categories["overnight"]["query_radius_m"] == pytest.approx(4000.0)

    places = Path(run) / "places"
    assert _query_vertices(places / "query-water-1-001.overpassql") > _query_vertices(
        places / "query-overnight-1-001.overpassql"
    )


def test_an_explicit_vertex_spacing_overrides_the_derived_one(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    _fake_overpass(monkeypatch)
    run = _wanting(capsys, tmp_path, "water", "overnight")
    _, envelope = _run(
        capsys,
        "find-places-along-route",
        str(multi_day_gpx),
        "--run",
        run,
        "--vertex-spacing-m",
        "500",
    )

    categories = envelope["data"]["categories"]
    assert categories["water"]["vertex_spacing_m"] == pytest.approx(500.0)
    assert categories["overnight"]["vertex_spacing_m"] == pytest.approx(500.0)


def test_find_places_lists_its_artifacts_when_the_run_closes(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    _fake_overpass(monkeypatch)
    run = _wanting(capsys, tmp_path, "water")
    _run(
        capsys,
        "find-places-along-route",
        str(multi_day_gpx),
        "--run",
        run,
    )

    _, closed = _run(capsys, "close-run", "--run", run, "--status", "abandoned")
    assert "places/places-001.json" in closed["data"]["artifacts"]
    assert "places/sources-001.json" in closed["data"]["artifacts"]


def test_a_failed_category_is_unknown_and_the_rest_still_answer(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    """One lost query must not read as an empty stretch of road."""
    _fake_overpass(monkeypatch, fail={"overnight"})
    run = _wanting(capsys, tmp_path, "water", "overnight")

    code, envelope = _run(
        capsys,
        "find-places-along-route",
        str(multi_day_gpx),
        "--run",
        run,
    )

    assert code == EXIT_OK
    assert envelope["status"] == "warning"
    assert envelope["data"]["categories"]["overnight"]["found"] is None
    assert envelope["data"]["categories"]["water"]["found"] == 2
    assert _issue(envelope, "places_query_failed")["detail"]["category"] == "overnight"
    assert "Not retrieved: overnight" in envelope["message"]


def test_every_category_failing_is_an_input_error(capsys, tmp_path, multi_day_gpx, monkeypatch):
    """A survey that found nothing because the service was down is not a survey."""
    _fake_overpass(monkeypatch, fail={"water", "overnight", "other"})
    run = _wanting(capsys, tmp_path, "water", "overnight")

    code, envelope = _run(
        capsys,
        "find-places-along-route",
        str(multi_day_gpx),
        "--run",
        run,
    )

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"overpass_unreachable"}


def test_nothing_found_is_reported_as_a_negative_search_result(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    empty = (OVERPASS_FIXTURES / "empty.json").read_text(encoding="utf-8")
    _fake_overpass(monkeypatch, bodies={"water": empty})
    run = _wanting(capsys, tmp_path, "water")

    code, envelope = _run(
        capsys,
        "find-places-along-route",
        str(multi_day_gpx),
        "--run",
        run,
    )

    assert code == EXIT_OK
    issue = _issue(envelope, "places_not_found")
    assert issue["severity"] == "info"
    assert "not evidence that nothing is there" in issue["message"]
    assert envelope["data"]["categories"]["water"]["found"] == 0


def test_a_long_stretch_without_a_service_is_a_warning(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    """The finding a stage proposal has to react to."""
    _fake_overpass(monkeypatch)
    run = _wanting(capsys, tmp_path, "water")

    code, envelope = _run(
        capsys,
        "find-places-along-route",
        str(multi_day_gpx),
        "--run",
        run,
        "--gap-warning-km",
        "20",
    )

    assert code == EXIT_OK
    gap = next(
        issue
        for issue in envelope["issues"]
        if issue["code"] == "long_service_gap" and issue["detail"]["category"] == "water"
    )
    assert gap["severity"] == "warning"
    assert gap["detail"]["length_km"] > 20
    # Water is answered from every source of it, the taps one of three (D-35).
    assert gap["detail"]["answered_from"] == ["supplies", "food", "water"]
    assert "km with no supplies, food or water points found" in gap["message"]


def test_a_water_gap_names_a_source_that_could_not_be_retrieved(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    """A failed shop query is unknown inside the water row, not a stretch without water."""
    _fake_overpass(monkeypatch, fail={"other"})
    run = _wanting(capsys, tmp_path, "water")

    _, envelope = _run(
        capsys,
        "find-places-along-route",
        str(multi_day_gpx),
        "--run",
        run,
        "--gap-warning-km",
        "20",
    )

    gap = next(
        issue
        for issue in envelope["issues"]
        if issue["code"] == "long_service_gap" and issue["detail"]["category"] == "water"
    )
    assert gap["detail"]["answered_from"] == ["water"]
    assert gap["detail"]["unknown_categories"] == ["supplies", "food"]
    assert "Unknown for supplies, food, whose query failed in this run." in gap["message"]


def test_a_source_row_reads_as_prose_rather_than_a_format_string(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    """CATEGORIES already described each category and nothing used it."""
    _fake_overpass(monkeypatch)
    run = _new_run(capsys, tmp_path)

    _run(
        capsys,
        "find-places-along-route",
        str(multi_day_gpx),
        "--run",
        run,
    )

    sources = json.loads((Path(run) / "places" / "sources-001.json").read_text(encoding="utf-8"))
    titles = {source["title"] for source in sources}
    assert (
        "Restaurants, cafes, bars, pubs and takeaways, within 1.2 km of the route (OpenStreetMap)"
        in titles
    )
    food = next(source for source in sources if source["id"].startswith("osm-food-"))
    assert "OpenStreetMap food data" not in " ".join(titles)
    assert food["claim"].startswith("Restaurants, cafes, bars, pubs and takeaways")


def test_radius_can_be_overridden_per_category(capsys, tmp_path, multi_day_gpx, monkeypatch):
    _fake_overpass(monkeypatch)
    run = _wanting(capsys, tmp_path, "water")

    _, envelope = _run(
        capsys,
        "find-places-along-route",
        str(multi_day_gpx),
        "--run",
        run,
        "--radius",
        "water=1500",
    )

    assert envelope["data"]["categories"]["water"]["radius_m"] == 1500.0
    query = (Path(run) / "places" / "query-water-1-001.overpassql").read_text(encoding="utf-8")
    assert "around:1500" in query


def test_a_radius_override_for_an_unsearched_category_is_rejected(capsys, tmp_path, multi_day_gpx):
    run = _wanting(capsys, tmp_path, "water")
    code, _ = _run(
        capsys,
        "find-places-along-route",
        str(multi_day_gpx),
        "--run",
        run,
        "--radius",
        "overnight=9000",
    )
    assert code == EXIT_INPUT_ERROR


def test_find_places_requires_a_run(capsys, multi_day_gpx):
    """Every query is a source record, and the run is where evidence lives."""
    code, envelope = _run_exiting(capsys, "find-places-along-route", str(multi_day_gpx))
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_arguments"}


def test_the_route_table_joins_terrain_and_counts_without_a_pacing(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    """One table, because a day is read from all three together."""
    _fake_overpass(monkeypatch)
    run = _wanting(capsys, tmp_path, "water")

    code, envelope = _run(
        capsys,
        "find-places-along-route",
        str(multi_day_gpx),
        "--run",
        run,
    )

    assert code == EXIT_OK
    reported = envelope["data"]["route_bins"]
    assert reported["bin_km"] == 1.0
    table = json.loads(Path(reported["path"]).read_text(encoding="utf-8"))
    assert table["categories"]["water"]["found"] == 2
    assert sum(b["counts"]["water"] for b in table["bins"]) == 2
    first = table["bins"][0]
    assert {"ascent_m", "counts"} <= set(first)
    # Discovery runs before the request, so it times nothing (D-23).
    assert "riding_min" not in first and "assumptions" not in table


def test_the_route_table_leaves_the_route_steps_profile_alone(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    """D-22 one step out: the terrain is recomputed, not written into §2's file."""
    _fake_overpass(monkeypatch)
    run = _wanting(capsys, tmp_path, "water")
    _run(capsys, "inspect-route", str(multi_day_gpx), "--run", run)
    profile = next((Path(run) / "route").glob("profile-*.json"))
    before = profile.read_text(encoding="utf-8")

    _run(
        capsys,
        "find-places-along-route",
        str(multi_day_gpx),
        "--run",
        run,
    )

    assert profile.read_text(encoding="utf-8") == before
    table = next((Path(run) / "places").glob("route-bins-*.json"))
    terrain = json.loads(table.read_text(encoding="utf-8"))
    measured = json.loads(before)
    assert terrain["ascent_threshold_m"] == measured["ascent_threshold_m"]
    assert [b["ascent_m"] for b in terrain["bins"]] == [b["ascent_m"] for b in measured["bins"]]


@pytest.mark.parametrize("case", ["none", "partial", "sparse"])
def test_a_track_with_missing_elevation_is_staged_and_checked_as_flat(
    capsys, tmp_path, monkeypatch, case
):
    """D-09, through the real profile: the day's climbing is the one inspect-route reports."""
    _fake_overpass(monkeypatch)
    trackpoints = []
    for i in range(40):
        lat, level = 49.0 + i * (0.018 if case == "sparse" else 0.006), 100 + (i % 11) * 25
        measured = case == "sparse" or (case == "partial" and not 10 <= i < 18)
        ele = f"<ele>{level}</ele>" if measured else ""
        trackpoints.append(f'<trkpt lat="{lat:.4f}" lon="20.0">{ele}</trkpt>')
    track = tmp_path / "gaps.gpx"
    track.write_text(
        '<?xml version="1.0"?>'
        '<gpx version="1.1" creator="t" xmlns="http://www.topografix.com/GPX/1/1">'
        f"<trk><trkseg>{''.join(trackpoints)}</trkseg></trk></gpx>",
        encoding="utf-8",
    )
    run = _new_run(capsys, tmp_path)
    trip = TripRequest(
        title="Test",
        track=str(track),
        default_start_time="07:00",
        days=1,
        limits={"max_ascent_m": 3000, "max_day_duration_h": 14},
    )
    open_run(run).write_revision(
        "request-record",
        RequestRecord(request=trip, source="test").model_dump(mode="json"),
        directory="input",
    )

    _, inspected = _run(capsys, "inspect-route", str(track), "--run", run)
    _, found = _run(capsys, "find-places-along-route", str(track), "--run", run)
    code, proposed = _run(capsys, "propose-stages", "--run", run)

    warned = {"none": "no_elevation", "partial": "partial_elevation"}.get(case)
    elevation = {"no_elevation", "partial_elevation"} & _issue_codes(inspected)
    assert elevation == ({warned} if warned else set())
    assert found["data"]["route_bins"]["bin_count"] > 1
    assert code == EXIT_OK, proposed
    variant = proposed["data"]["variants"][0]
    assert variant["meets_hard_limits"] is True
    ascent = variant["days"][0]["ascent_m"]
    assert ascent == pytest.approx(inspected["data"]["ascent_m"], abs=1.0)
    assert (ascent == 0.0) == (case == "none")


def test_a_second_search_is_its_own_pass_and_destroys_nothing(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    """D-22 lifted: a pass is a numbered call, so the refusal has nothing to prevent.

    D-22 exists because the second search replaced the first one's query, raw answer
    and positioned candidates in place. Numbering the pass removes the
    collision instead of forbidding the call, and both answers stay readable
    with the parameters that produced each in its row.
    """
    _fake_overpass(monkeypatch)
    run = _wanting(capsys, tmp_path, "water")
    args = (
        "find-places-along-route",
        str(multi_day_gpx),
        "--run",
        run,
    )
    _run(capsys, *args)
    first = (Path(run) / "places" / "places-001.json").read_text(encoding="utf-8")

    # --refresh carries nothing, so the second pass asks every query again.
    code, envelope = _run(capsys, *args, "--gap-warning-km", "12", "--refresh")

    assert code == EXIT_OK
    assert envelope["data"]["detail"]["pass"] == 2
    assert envelope["data"]["detail"]["path"].endswith("places/places-002.json")
    # The first pass is untouched, and each row carries what distinguished the
    # call rather than leaving it in the filename.
    assert (Path(run) / "places" / "places-001.json").read_text(encoding="utf-8") == first
    rows = [
        row
        for row in json.loads((Path(run) / "manifest.json").read_text(encoding="utf-8"))[
            "documents"
        ]
        if row["kind"] == "places"
    ]
    assert [row["parameters"]["gap_warning_km"] for row in rows] == [30.0, 12.0]
    assert [row["path"] for row in rows] == ["places/places-001.json", "places/places-002.json"]
    # Every chunk's query and answer is numbered with its pass, so the first
    # pass's evidence is still there beside the second's.
    chunks = sorted(
        {int(path.stem.split("-")[2]) for path in (Path(run) / "places").glob("raw-water-*.json")}
    )
    assert sorted(path.name for path in (Path(run) / "places").glob("raw-water-*")) == sorted(
        f"raw-water-{chunk}-{number:03d}.json" for chunk in chunks for number in (1, 2)
    )
    assert [entry for entry in rows[1]["derived_from"] if "-water-" in entry] == [
        entry
        for chunk in chunks
        for entry in (
            f"places/query-water-{chunk}-002.overpassql",
            f"places/raw-water-{chunk}-002.json",
        )
    ]


def test_a_pass_without_a_request_is_the_first_pass_and_water_reads_not_searched(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    """D-35: water never fetched is no water gap and no "no water"."""
    calls = _fake_overpass(monkeypatch)
    run = _new_run(capsys, tmp_path)

    code, envelope = _run(capsys, "find-places-along-route", str(multi_day_gpx), "--run", run)

    assert code == EXIT_OK
    assert "water" not in calls and "overnight" not in calls
    water = envelope["data"]["categories"]["water"]
    assert water == {
        "found": None,
        "radius_m": 400.0,
        "vertex_spacing_m": None,
        "query_radius_m": None,
        "status": "not_searched",
    }
    assert "Not searched: overnight, water, toilets." in envelope["message"]
    text = json.dumps(envelope).lower()
    assert "no water" not in text
    for issue in envelope["issues"]:
        assert issue["detail"].get("category") not in ("overnight", "toilets")
    # The fixture's shops and food answer empty, so the water row's gap is the
    # route; water points are named as not searched, never as none found.
    water_gap = next(
        issue
        for issue in envelope["issues"]
        if issue["code"] == "long_service_gap" and issue["detail"]["category"] == "water"
    )
    assert water_gap["detail"]["answered_from"] == ["supplies", "food"]
    assert water_gap["detail"]["unknown_categories"] == ["water"]
    assert "Not searched: water points" in water_gap["message"]
    assert envelope["data"]["water"]["water_points"] == "not_searched"
    # Every gap names the categories it cannot speak for.
    for name, entry in envelope["data"]["categories"].items():
        if entry.get("longest_gap"):
            assert {"water", "toilets", "overnight"} <= set(
                entry["longest_gap_unknown_categories"]
            ), name
    table = json.loads(Path(envelope["data"]["route_bins"]["path"]).read_text(encoding="utf-8"))
    assert table["categories"]["water"]["status"] == "not_searched"
    assert all("water" not in b["counts"] for b in table["bins"])


def test_a_category_the_request_adds_is_fetched_alone_into_a_new_pass(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    """D-84: the first pass is carried, the missing category fetched."""
    calls = _fake_overpass(monkeypatch)
    run = _new_run(capsys, tmp_path)
    args = ("find-places-along-route", str(multi_day_gpx), "--run", run)
    _run(capsys, *args)
    first_calls = len(calls)

    _want(run, "water")
    code, envelope = _run(capsys, *args)

    assert code == EXIT_OK
    assert set(calls[first_calls:]) == {"water"}
    water_calls = len(calls) - first_calls
    assert envelope["data"]["detail"]["pass"] == 2
    assert envelope["data"]["categories"]["water"]["found"] == 2
    assert envelope["data"]["categories"]["food"]["status"] == "ok"
    parameters = envelope["data"]["detail"]["parameters"]
    assert parameters["fetched"] == "water"
    assert parameters["carried_from"] == "places/places-001.json"
    derived = envelope["data"]["detail"]["derived_from"]
    assert derived[:2] == ["places/places-001.json", "input/request-record-v1.json"]
    sources = json.loads(Path(envelope["data"]["detail"]["sources"]).read_text(encoding="utf-8"))
    ids = {source["id"] for source in sources}
    assert "osm-water-1" in ids and "osm-food-1" in ids

    # A third call with nothing missing asks nothing, and still writes its pass.
    code, envelope = _run(capsys, *args)
    assert len(calls) == first_calls + water_calls
    assert envelope["data"]["detail"]["pass"] == 3
    assert envelope["data"]["categories"]["water"]["found"] == 2


def test_a_request_that_is_not_a_single_day_fetches_overnight(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    calls = _fake_overpass(monkeypatch)
    run = _wanting(capsys, tmp_path, days=2)

    _, envelope = _run(capsys, "find-places-along-route", str(multi_day_gpx), "--run", run)

    assert "overnight" in calls and "water" not in calls
    assert envelope["data"]["categories"]["overnight"]["status"] == "ok"


def test_long_routes_are_queried_in_chunks(capsys, tmp_path, multi_day_gpx, monkeypatch):
    """One request per category per chunk, so a timeout costs one stretch."""
    calls = _fake_overpass(monkeypatch)
    run = _wanting(capsys, tmp_path, "water")
    _run(
        capsys,
        "find-places-along-route",
        str(multi_day_gpx),
        "--run",
        run,
        "--query-budget",
        "304",
    )

    assert calls.count("water") == 2
    # The duplicate id across chunk corridors is counted once.
    detail = json.loads((Path(run) / "places" / "places-001.json").read_text(encoding="utf-8"))
    assert len(detail["places"]) == 2


def test_places_from_outside_the_radius_are_discarded_and_reported(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    """An endpoint answering a different query than the one sent must be visible."""
    far = json.dumps(
        {
            "version": 0.6,
            "elements": [
                {
                    "type": "node",
                    "id": 5001,
                    "lat": 49.9,
                    "lon": 21.5,
                    "tags": {"amenity": "drinking_water"},
                }
            ],
        }
    )
    _fake_overpass(monkeypatch, bodies={"water": far})
    run = _wanting(capsys, tmp_path, "water")

    code, envelope = _run(
        capsys,
        "find-places-along-route",
        str(multi_day_gpx),
        "--run",
        run,
    )

    assert code == EXIT_OK
    issue = _issue(envelope, "places_outside_radius")
    assert issue["severity"] == "warning"
    assert issue["detail"]["category"] == "water"
    assert envelope["data"]["categories"]["water"]["found"] == 0


def test_a_place_past_the_radius_but_inside_the_query_is_dropped_without_a_warning(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    """Under the floor, the server returns places out to 1200 m by design (D-52).

    They are filtered back to the category's 400 m, and that is not the endpoint
    answering a different query: only a place past the query radius is.
    """
    from gpx_to_trip.geo import haversine_m
    from gpx_to_trip.gpx_io import load_track

    track = load_track(multi_day_gpx).points
    # Somewhere 750-1150 m from the nearest track point: past 400 m plus the
    # 300 m centre tolerance, inside the 1200 m query.
    place = next(
        candidate
        for anchor in track[:: max(1, len(track) // 40)]
        for dlat, dlon in ((0.009, 0.0), (-0.009, 0.0), (0.0, 0.0135), (0.0, -0.0135))
        if 750.0
        < min(
            haversine_m(candidate := Point(anchor.lat + dlat, anchor.lon + dlon), p) for p in track
        )
        < 1150.0
    )
    body = json.dumps(
        {
            "version": 0.6,
            "elements": [
                {
                    "type": "node",
                    "id": 5002,
                    "lat": place.lat,
                    "lon": place.lon,
                    "tags": {"amenity": "drinking_water"},
                }
            ],
        }
    )
    _fake_overpass(monkeypatch, bodies={"water": body})
    run = _wanting(capsys, tmp_path, "water")

    _, envelope = _run(
        capsys,
        "find-places-along-route",
        str(multi_day_gpx),
        "--run",
        run,
    )

    assert envelope["data"]["categories"]["water"]["found"] == 0
    assert not any(i["code"] == "places_outside_radius" for i in envelope["issues"])


def test_places_response_stays_small(capsys, tmp_path, multi_day_gpx, monkeypatch):
    _fake_overpass(monkeypatch)
    run = _new_run(capsys, tmp_path)
    _, envelope = _run(capsys, "find-places-along-route", str(multi_day_gpx), "--run", run)

    assert len(json.dumps(envelope)) < 10000


def test_every_category_reports_the_same_route_in_its_query_events(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    """A chunk's span is route kilometres, whatever spacing the category used.

    The fault this guards against was visible in a real run and in no test:
    `attraction` at 1875 m reported a 48.3 km route and `water` at 300 m
    reported 57.7 km, for one 64.7 km track, because both spans were measured
    on the thinned line. The spans sit beside `places.json`'s `at_km`, so two
    kilometre domains in one artifact is a unit collision.
    """
    _fake_overpass(monkeypatch)
    run = _wanting(capsys, tmp_path, "water", "overnight")
    _, envelope = _run(
        capsys,
        "find-places-along-route",
        str(multi_day_gpx),
        "--run",
        run,
    )

    route_km = envelope["data"]["length_km"]
    events = [
        event
        for event in _events(run)
        if event["kind"] == "overpass_query" and event["category"] in ("water", "overnight")
    ]
    spacings = {event["radius_m"] for event in events}
    finishes = {
        event["category"]: max(e["to_km"] for e in events if e["category"] == event["category"])
        for event in events
    }

    assert len(spacings) == 2, "the two categories must have been queried at different radii"
    assert len(set(finishes.values())) == 1, finishes
    for category, finish in finishes.items():
        # The response rounds its length to a tenth; the events do not.
        assert finish == pytest.approx(route_km, abs=0.1), category
    assert min(event["from_km"] for event in events) == 0.0


# --- find-places-along-route: the response cache -----------------------------


def _places_events(run: str, category: str | None = None) -> list[dict]:
    return [
        event
        for event in _events(run)
        if event["kind"] == "overpass_query" and category in (None, event["category"])
    ]


def _find_water(capsys, run: str, gpx, *extra: str) -> dict:
    _, envelope = _run(
        capsys,
        "find-places-along-route",
        str(gpx),
        "--run",
        run,
        *extra,
    )
    return envelope


def test_the_cache_lives_beside_the_runs_not_inside_one(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    """Inside a run it would be listed as that run's evidence, and be inert.

    Shared across runs is the point: replanning the same track is the session
    where hits matter.
    """
    _fake_overpass(monkeypatch)
    run = _wanting(capsys, tmp_path, "water")
    _find_water(capsys, run, multi_day_gpx)

    assert list((tmp_path / ".cache" / "overpass").rglob("*.json"))
    assert not (Path(run) / ".cache").exists()
    assert not any(".cache" in artifact for artifact in _run_artifacts(capsys, run))


def _run_artifacts(capsys, run: str) -> list[str]:
    _, envelope = _run(capsys, "close-run", "--run", run, "--status", "abandoned")
    return envelope["data"]["artifacts"]


def _without_pass_paths(data: dict) -> dict:
    """The answer with the per-pass paths dropped, so two passes compare."""
    stripped = {key: value for key, value in data.items() if key not in ("detail", "route_bins")}
    stripped["detail_count"] = data["detail"]["count"]
    stripped["bin_count"] = (data["route_bins"] or {}).get("bin_count")
    return stripped


def test_a_second_identical_call_is_served_from_the_cache(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    """The same track and category twice sends one set of queries, not two."""
    calls = _fake_overpass(monkeypatch)
    run = _wanting(capsys, tmp_path, "water")

    first = _find_water(capsys, run, multi_day_gpx)
    sent = len(calls)
    # Another run over the same track: within one run the pass is carried, so
    # nothing would be asked at all.
    again = _wanting(capsys, tmp_path, "water", slug="again")
    second = _find_water(capsys, again, multi_day_gpx)

    assert sent > 0
    assert len(calls) == sent, "the repeated call reached the endpoint again"
    # Apart from which pass wrote them: a second call is its own pass (D-43),
    # so the paths differ by design while the answer must not.
    assert _without_pass_paths(second["data"]) == _without_pass_paths(first["data"]), (
        "a hit and a miss must answer the same"
    )

    events = _places_events(run) + _places_events(again)
    assert [event["cached"] for event in events] == [False] * sent + [True] * sent
    # The first-pass categories answer empty from this fixture; none failed.
    assert all(event["status"] in ("ok", "empty") for event in events)


def test_a_cache_hit_is_logged_with_the_entrys_age(capsys, tmp_path, multi_day_gpx, monkeypatch):
    """Without the age the log shows a two-millisecond Overpass query.

    That is what would make the recorded cost of a category meaningless.
    """
    _fake_overpass(monkeypatch)
    run = _wanting(capsys, tmp_path, "water")
    _find_water(capsys, run, multi_day_gpx)

    fetched_at = datetime.now(UTC) - timedelta(days=4)
    cache = FileCache(tmp_path / ".cache" / "overpass")
    query = (Path(run) / "places" / "query-water-1-001.overpassql").read_text(encoding="utf-8")
    body = (Path(run) / "places" / "raw-water-1-001.json").read_text(encoding="utf-8")
    cache.put(DEFAULT_ENDPOINT, query, body, empty=False, now=fetched_at)

    again = _wanting(capsys, tmp_path, "water", slug="again")
    _find_water(capsys, again, multi_day_gpx)

    # The seeded entry is chunk 1's; the later chunks were cached by the first
    # call moments ago and would report an age of nearly nothing.
    hit = next(e for e in _places_events(again, "water") if e["cached"] and e["chunk"] == 1)
    assert hit["age_s"] == pytest.approx(timedelta(days=4).total_seconds(), rel=0.01)
    assert hit["category"] == "water"
    assert hit["chunk"] == 1
    assert hit["elements"] > 0
    assert len(hit["digest"]) == 12


def test_a_source_record_carries_the_age_of_what_it_served(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    """R-05 and D-12: a month-old answer is never shown as newly retrieved."""
    _fake_overpass(monkeypatch)
    run = _wanting(capsys, tmp_path, "water")
    _find_water(capsys, run, multi_day_gpx)

    # Inside the entry's usable life: an older one would correctly be a miss.
    fetched_at = datetime.now(UTC) - timedelta(days=11)
    cache = FileCache(tmp_path / ".cache" / "overpass")
    query = (Path(run) / "places" / "query-water-1-001.overpassql").read_text(encoding="utf-8")
    body = (Path(run) / "places" / "raw-water-1-001.json").read_text(encoding="utf-8")
    cache.put(DEFAULT_ENDPOINT, query, body, empty=False, now=fetched_at)

    again = _wanting(capsys, tmp_path, "water", slug="again")
    _find_water(capsys, again, multi_day_gpx)

    newest = max((Path(again) / "places").glob("sources-*.json"))
    sources = json.loads(newest.read_text(encoding="utf-8"))
    water = next(s for s in sources if s["id"] == "osm-water-1")
    retrieved = Source.model_validate(water).retrieved_at
    assert retrieved == fetched_at


def test_the_message_says_what_came_from_the_cache_and_what_was_queried(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    """D-84: run `20261118T172107Z` told the rider a pass was all cached
    while `rest` was queried for 125 s."""
    _fake_overpass(monkeypatch)
    first = _wanting(capsys, tmp_path)
    _find_water(capsys, first, multi_day_gpx)
    first_pass = {e["category"] for e in _places_events(first)}

    # Another run, which adds water: the first pass is cached, water is not.
    again = _wanting(capsys, tmp_path, "water", slug="again")
    envelope = _find_water(capsys, again, multi_day_gpx)

    total = len(first_pass) + 1
    assert (
        f" {total} categories: {len(first_pass)} from cache (under 1 h old), 1 queried ("
        in envelope["message"]
    )


def test_no_cache_queries_every_time_and_stores_nothing(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    calls = _fake_overpass(monkeypatch)
    run = _wanting(capsys, tmp_path, "water")

    _find_water(capsys, run, multi_day_gpx, "--no-cache")
    sent = len(calls)
    again = _wanting(capsys, tmp_path, "water", slug="again")
    _find_water(capsys, again, multi_day_gpx, "--no-cache")

    assert len(calls) == sent * 2
    assert not (tmp_path / ".cache").exists()
    assert all(event["cached"] is False for event in _places_events(run) + _places_events(again))


def test_refresh_replaces_what_the_cache_held(capsys, tmp_path, multi_day_gpx, monkeypatch):
    calls = _fake_overpass(monkeypatch)
    run = _wanting(capsys, tmp_path, "water")

    _find_water(capsys, run, multi_day_gpx)
    sent = len(calls)
    _find_water(capsys, run, multi_day_gpx, "--refresh")

    assert len(calls) == sent * 2
    assert all(event["cached"] is False for event in _places_events(run))


def test_a_failed_query_is_logged_and_not_cached(capsys, tmp_path, multi_day_gpx, monkeypatch):
    calls = _fake_overpass(monkeypatch, fail={"water"})
    run = _wanting(capsys, tmp_path, "water")

    _find_water(capsys, run, multi_day_gpx)
    sent = calls.count("water")
    _find_water(capsys, run, multi_day_gpx)

    # The failed category is asked again; what answered is carried.
    assert calls.count("water") == sent * 2, "a stored failure would make an outage permanent"
    assert [event["status"] for event in _places_events(run, "water")] == ["failed", "failed"]
    assert _places_events(run, "water")[0]["error"]


def test_a_rejected_partial_answer_is_logged_with_what_was_discarded(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    """The log is what says whether truncated answers happen, and how large they are."""
    from gpx_to_trip.overpass import OverpassIncomplete

    def truncated(endpoint, query, **kwargs):
        raise OverpassIncomplete("runtime error: Query run out of memory", 7)

    monkeypatch.setattr("gpx_to_trip.overpass.fetch", truncated)
    run = _wanting(capsys, tmp_path, "water")

    _find_water(capsys, run, multi_day_gpx)

    event = _places_events(run)[0]
    assert event["status"] == "failed"
    assert event["remark"] == "runtime error: Query run out of memory"
    assert event["rejected_elements"] == 7
    assert "7 elements was rejected" in event["error"]


def test_an_ordinary_failure_carries_no_remark_fields(capsys, tmp_path, multi_day_gpx, monkeypatch):
    _fake_overpass(monkeypatch, fail={"water"})
    run = _wanting(capsys, tmp_path, "water")

    _find_water(capsys, run, multi_day_gpx)

    event = _places_events(run)[0]
    assert "remark" not in event and "rejected_elements" not in event


def test_a_cache_dir_can_be_given(capsys, tmp_path, multi_day_gpx, monkeypatch):
    _fake_overpass(monkeypatch)
    run = _wanting(capsys, tmp_path, "water")
    elsewhere = tmp_path / "shared-cache"

    _find_water(capsys, run, multi_day_gpx, "--cache-dir", str(elsewhere))

    assert list(elsewhere.rglob("*.json"))
    assert not (tmp_path / ".cache").exists()


# --- match-stops -------------------------------------------------------------


def _day_response(capsys, gpx, run: str, tmp_path) -> Path:
    _, envelope = _run(
        capsys, "evaluate-day", "--start-time", "08:00", "--gpx", str(gpx), "--run", run
    )
    path = tmp_path / "day.json"
    path.write_text(json.dumps(envelope), encoding="utf-8")
    return path


def _write_bins(run: str) -> None:
    """A table with one dense kilometre, so the rule has a window to find.

    Written through the run, so it is a numbered document with a manifest row
    the way a real pass writes one (D-43).
    """
    open_run(run).write_document(
        "route-bins",
        {
            "categories": {"attraction": {"radius_m": 2500.0}},
            "bins": [
                {"from_km": 0.0, "to_km": 1.0, "counts": {"attraction": 8}},
                {"from_km": 1.0, "to_km": 2.0, "counts": {"attraction": 1}},
                {"from_km": 2.0, "to_km": 3.0, "counts": {"attraction": 1}},
                {"from_km": 3.0, "to_km": 4.0, "counts": {"attraction": 1}},
            ],
        },
        directory="places",
    )


def _save_request(capsys, tmp_path, run: str, mandatory: list[str], name: str = "record") -> str:
    request = {
        "title": "Bardo to Swidnica",
        "track": "example/single-day.gpx",
        "default_start_time": "08:00",
        "mandatory_stops": mandatory,
    }
    stated = {"default_start_time": "eight in the morning"}
    quotes = {"mandatory_stops": {line: [f"I want to see {line}"] for line in mandatory}}
    path = _write(
        tmp_path / f"{name}.json",
        {
            "request": request,
            "stated": stated,
            "quotes": quotes if mandatory else {},
            "source": "conversation with the rider",
        },
    )
    code, envelope = _run(capsys, "save-request", path, "--run", run)
    assert code == EXIT_OK, envelope
    return envelope["data"]["path"]


def _readings(tmp_path, readings: list[dict], name: str = "readings") -> str:
    """A draft naming each line by its id, written from readings that quote it, for legibility."""
    drafts = [
        {"candidate_id": candidate_id(r.pop("field"), r.pop("line")), **r} if "line" in r else r
        for r in (dict(r) for r in readings)
    ]
    return _write(tmp_path / f"{name}.json", {"readings": drafts})


def _grodno_run(capsys, tmp_path, single_day_gpx) -> str:
    run = _searched_run(
        capsys,
        tmp_path,
        single_day_gpx,
        [
            _found("Zamek Grodno", 38.0, category="attraction", osm_id=1),
            _found("Biedronka", 64.2, category="supplies", osm_id=2),
            _found("Biedronka", 64.6, category="supplies", osm_id=3),
        ],
        {"attraction": 500.0, "supplies": 300.0},
    )
    _save_request(capsys, tmp_path, run, ["Zamek Grodno", "Biedronka"])
    return run


def _resolve(capsys, tmp_path, run: str, *extra: str) -> tuple[int, dict]:
    readings = _readings(
        tmp_path,
        [
            {
                "field": "mandatory_stops",
                "line": "Zamek Grodno",
                "name": "Zamek Grodno",
                "kind": "attraction",
            },
            {
                "field": "mandatory_stops",
                "line": "Biedronka",
                "name": "Biedronka",
                "kind": "resupply",
            },
        ],
    )
    return _run(capsys, "resolve-stops", readings, "--run", run, *extra)


def test_resolve_stops_writes_the_first_version_naming_what_it_read(
    capsys, tmp_path, single_day_gpx
):
    run = _grodno_run(capsys, tmp_path, single_day_gpx)

    code, envelope = _resolve(capsys, tmp_path, run)

    # Biedronka is two objects, so the call warns and leaves it to the agent.
    assert code == EXIT_OK
    assert _issue_codes(envelope) == {"stop_unresolved"}
    data = envelope["data"]
    assert data["counts"] == {"place": 1, "position": 0, "unresolved": 1}
    assert data["request_record"]["chosen"] == "newest"
    assert data["places_read"]["chosen"] == "newest"
    assert Path(data["path"]).relative_to(run).as_posix() == "stops/stop-candidates-v1.json"

    written = json.loads(Path(data["path"]).read_text(encoding="utf-8"))
    assert written["request_record"] == "input/request-record-v1.json"
    assert written["places"].startswith("places/places-")
    row = open_run(run).latest_document("stop-candidates")
    assert row["derived_from"] == [written["request_record"], written["places"]]


def test_resolve_stops_refuses_a_run_with_no_pass_or_no_request(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    readings = _readings(tmp_path, [])

    code, envelope = _run(capsys, "resolve-stops", readings, "--run", run)
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"request_missing"}

    _save_request(capsys, tmp_path, run, [])
    code, envelope = _run(capsys, "resolve-stops", readings, "--run", run)
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"places_unreadable"}


def test_resolve_stops_with_no_stop_lines_records_an_empty_answer(capsys, tmp_path, single_day_gpx):
    run = _searched_run(capsys, tmp_path, single_day_gpx, [], {"food": 100.0})
    _save_request(capsys, tmp_path, run, [])

    code, envelope = _run(capsys, "resolve-stops", _readings(tmp_path, []), "--run", run)

    assert code == EXIT_OK
    assert envelope["data"]["candidates"] == []
    assert Path(envelope["data"]["path"]).is_file()


def test_resolve_stops_refuses_an_id_the_request_does_not_hold_and_writes_nothing(
    capsys, tmp_path, single_day_gpx
):
    run = _grodno_run(capsys, tmp_path, single_day_gpx)
    # The id of a line as it was before an edit: "Grodno castle" is now "Zamek Grodno".
    readings = _readings(
        tmp_path,
        [
            {"field": "mandatory_stops", "line": "Grodno castle", "kind": "attraction"},
            {"field": "mandatory_stops", "line": "Biedronka", "kind": "resupply"},
        ],
    )

    code, envelope = _run(capsys, "resolve-stops", readings, "--run", run)

    # Refused by a check, as save-request refuses a record: nothing is written.
    assert code == EXIT_CHECKS_FAILED
    assert _issue_codes(envelope) == {"stop_line_not_in_request"}
    issue = _issue(envelope, "stop_line_not_in_request")
    assert issue["detail"]["candidate_ids"] == [candidate_id("mandatory_stops", "Grodno castle")]
    assert candidate_id("mandatory_stops", "Zamek Grodno") in issue["message"]
    assert open_run(run).latest_document("stop-candidates") is None


def test_resolve_stops_stores_each_line_as_the_request_holds_it(capsys, tmp_path, single_day_gpx):
    run = _grodno_run(capsys, tmp_path, single_day_gpx)
    code, envelope = _resolve(capsys, tmp_path, run)
    assert code == EXIT_OK, envelope
    stored = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
    assert [(c["reading"]["field"], c["reading"]["line"]) for c in stored["candidates"]] == [
        ("mandatory_stops", "Zamek Grodno"),
        ("mandatory_stops", "Biedronka"),
    ]


def test_resolve_stops_against_an_older_request_warns(capsys, tmp_path, single_day_gpx):
    run = _grodno_run(capsys, tmp_path, single_day_gpx)
    _save_request(capsys, tmp_path, run, ["Zamek Grodno", "Biedronka", "Bardo"], name="v2")

    code, envelope = _resolve(
        capsys, tmp_path, run, "--request", str(Path(run) / "input/request-record-v1.json")
    )

    assert code == EXIT_OK
    assert "request_superseded" in _issue_codes(envelope)
    assert envelope["data"]["request_record"]["chosen"] == "named"


def test_resolve_stops_refuses_a_request_record_from_outside_the_run(
    capsys, tmp_path, single_day_gpx
):
    run = _grodno_run(capsys, tmp_path, single_day_gpx)
    foreign = _write(tmp_path / "elsewhere" / "request-record-v1.json", {"request": {}})

    _, envelope = _resolve(capsys, tmp_path, run, "--request", foreign)

    assert _issue_codes(envelope) == {"input_outside_the_run"}


def _edited_draft(tmp_path, resolved: dict, osm_id: int) -> tuple[str, str]:
    """The written v1, edited the way the agent does: one outcome replaced."""
    document = json.loads(Path(resolved["data"]["path"]).read_text(encoding="utf-8"))
    unresolved = next(
        c for c in document["candidates"] if c["outcome"]["resolution"] == "unresolved"
    )
    unresolved["outcome"] = {
        "resolution": "place",
        "osm_type": "node",
        "osm_id": osm_id,
        "category": "supplies",
        "at_km": 0.0,
        "offset_m": 0.0,
    }
    return _write(tmp_path / "draft.json", document), unresolved["candidate_id"]


def test_save_stop_candidates_records_the_choice_against_what_v1_read(
    capsys, tmp_path, single_day_gpx
):
    run = _grodno_run(capsys, tmp_path, single_day_gpx)
    _, resolved = _resolve(capsys, tmp_path, run)
    draft, chosen_id = _edited_draft(tmp_path, resolved, 3)

    code, envelope = _run(capsys, "save-stop-candidates", draft, "--run", run)

    assert code == EXIT_OK
    assert envelope["status"] == "ok"
    data = envelope["data"]
    assert data["counts"] == {"place": 2, "position": 0, "unresolved": 0}
    assert data["revised"] == [chosen_id]
    chosen = next(c for c in data["candidates"] if c["candidate_id"] == chosen_id)
    # Refilled from the pass, not the draft's zeros.
    assert (chosen["outcome"]["at_km"], chosen["outcome"]["category"]) == (64.6, "supplies")
    assert Path(data["path"]).name == "stop-candidates-v2.json"
    row = open_run(run).latest_document("stop-candidates")
    assert row["derived_from"][-1] == "stops/stop-candidates-v1.json"
    assert data["supersedes"] == "stops/stop-candidates-v1.json"


def test_resolve_stops_keeps_what_save_stop_candidates_decided(capsys, tmp_path, single_day_gpx):
    """Route 2: every resolve-stops call dropped the decided outcomes."""
    run = _grodno_run(capsys, tmp_path, single_day_gpx)
    _, resolved = _resolve(capsys, tmp_path, run)
    draft, chosen_id = _edited_draft(tmp_path, resolved, 3)
    _run(capsys, "save-stop-candidates", draft, "--run", run)

    code, envelope = _resolve(capsys, tmp_path, run)

    assert code == EXIT_OK
    assert _issue_codes(envelope) == set()
    data = envelope["data"]
    assert data["carried"] == [chosen_id]
    chosen = next(c for c in data["candidates"] if c["candidate_id"] == chosen_id)
    assert chosen["outcome"]["osm_id"] == 3
    assert Path(data["path"]).name == "stop-candidates-v3.json"
    row = open_run(run).latest_document("stop-candidates")
    assert row["derived_from"][-1] == "stops/stop-candidates-v2.json"


def test_a_decision_follows_its_line_through_two_edits(capsys, tmp_path, single_day_gpx):
    """D-55: each request version's replaces names the edit, and resolve-stops follows both."""
    run = _grodno_run(capsys, tmp_path, single_day_gpx)
    _, resolved = _resolve(capsys, tmp_path, run)
    draft, chosen_id = _edited_draft(tmp_path, resolved, 3)
    _run(capsys, "save-stop-candidates", draft, "--run", run)
    line = "Biedronka"
    for index, edit in enumerate(("Biedronka, 10 min", "Biedronka, 15 min")):
        amendment = {
            "request": {"mandatory_stops": ["Zamek Grodno", edit]},
            "quotes": {"mandatory_stops": {edit: [f"make it {edit[-6:]}"]}},
            "replaces": [{"field": "mandatory_stops", "line": edit, "replaces": line}],
        }
        path = _write(tmp_path / f"amend-{index}.json", amendment)
        code, saved = _run(capsys, "save-request", path, "--amend", "--run", run)
        assert code == EXIT_OK, saved
        assert saved["data"]["replaces"] == amendment["replaces"]
        assert saved["data"]["quoted_items"] == {"mandatory_stops": 2}
        line = edit
    readings = _readings(
        tmp_path,
        [
            {
                "field": "mandatory_stops",
                "line": "Zamek Grodno",
                "name": "Zamek Grodno",
                "kind": "attraction",
            },
            {"field": "mandatory_stops", "line": line, "name": "Biedronka", "kind": "resupply"},
        ],
    )

    code, envelope = _run(capsys, "resolve-stops", readings, "--run", run)

    assert code == EXIT_OK, envelope
    data = envelope["data"]
    edited = next(c for c in data["candidates"] if c["reading"]["line"] == line)
    assert data["carried"] == [edited["candidate_id"]] != [chosen_id]
    assert edited["outcome"]["osm_id"] == 3
    assert _issue_codes(envelope) == {"stop_decision_carried_across_edit"}


def test_save_stop_candidates_refuses_a_place_the_pass_does_not_hold(
    capsys, tmp_path, single_day_gpx
):
    run = _grodno_run(capsys, tmp_path, single_day_gpx)
    _, resolved = _resolve(capsys, tmp_path, run)
    draft, _ = _edited_draft(tmp_path, resolved, 999)

    _, envelope = _run(capsys, "save-stop-candidates", draft, "--run", run)

    assert _issue_codes(envelope) == {"stop_place_not_in_pass"}
    assert open_run(run).latest_document("stop-candidates")["number"] == 1


def test_settle_stop_revises_one_line_without_the_whole_document(capsys, tmp_path, single_day_gpx):
    """D-55: the same revision as an edited draft, one line named."""
    run = _grodno_run(capsys, tmp_path, single_day_gpx)
    _, resolved = _resolve(capsys, tmp_path, run)
    chosen_id = next(
        c["candidate_id"]
        for c in resolved["data"]["candidates"]
        if c["outcome"]["resolution"] == "unresolved"
    )

    code, envelope = _run(capsys, "settle-stop", chosen_id, "--place", "node/3", "--run", run)

    assert code == EXIT_OK, envelope
    data = envelope["data"]
    assert data["revised"] == [chosen_id]
    chosen = next(c for c in data["candidates"] if c["candidate_id"] == chosen_id)
    assert (chosen["outcome"]["at_km"], chosen["outcome"]["category"]) == (64.6, "supplies")
    assert chosen["decided"] is True
    assert Path(data["path"]).name == "stop-candidates-v2.json"

    code, moved = _run(capsys, "settle-stop", chosen_id, "--position", "30.5", "--run", run)
    assert code == EXIT_OK, moved
    again = next(c for c in moved["data"]["candidates"] if c["candidate_id"] == chosen_id)
    assert again["outcome"] == {**again["outcome"], "resolution": "position", "at_km": 30.5}

    _, missing = _run(capsys, "settle-stop", chosen_id, "--place", "node/999", "--run", run)
    assert _issue_codes(missing) == {"stop_place_not_in_pass"}
    _, unknown = _run(capsys, "settle-stop", "no-such-line", "--position", "1", "--run", run)
    assert _issue_codes(unknown) == {"stop_candidate_not_found"}
    assert open_run(run).latest_document("stop-candidates")["number"] == 3


# --- query-places (D-84) ---------------------------------------------------------


def test_query_places_lists_a_stretch_without_the_pass_read_whole(capsys, tmp_path, single_day_gpx):
    run = _searched_run(
        capsys,
        tmp_path,
        single_day_gpx,
        [
            _found("Dino", 64.7, category="supplies", osm_id=1, tags={"shop": "supermarket"}),
            _found("Wiata", 64.6, category="rest", osm_id=2, tags={"amenity": "shelter"}),
            _found("Sklep", 82.5, category="supplies", osm_id=3),
        ],
        {"supplies": 1500.0, "rest": 600.0},
    )

    code, envelope = _run(capsys, "query-places", "--run", run, "--from-km", "60", "--to-km", "70")

    assert code == EXIT_OK, envelope
    data = envelope["data"]
    assert [p["name"] for p in data["places"]] == ["Wiata", "Dino"]
    assert (data["matched"], data["listed"]) == (2, 2)
    assert "lat" not in data["places"][0]
    assert data["places_read"]["chosen"] == "newest"
    assert (data["breakdown"], data["breakdown_omitted"]) == ([], 0)
    assert "By tag" not in envelope["message"]


def test_query_places_past_the_response_cap_keeps_the_cheapest_to_reach(
    capsys, tmp_path, single_day_gpx
):
    """A cut drops the farthest off the track, never the end of the stretch."""
    count = MAX_REPORTED_ITEMS + 2
    run = _searched_run(
        capsys,
        tmp_path,
        single_day_gpx,
        [
            _found(
                f"Shop {i}",
                1.0 + i,
                category="supplies",
                osm_id=i,
                offset_m=10.0 * i,
                tags={"shop": "supermarket"},
            )
            for i in range(1, count + 1)
        ],
        {"supplies": 1500.0},
    )
    run_far = _found(
        "Far off, first",
        0.5,
        category="supplies",
        osm_id=99,
        offset_m=1400.0,
        tags={"shop": "supermarket"},
    )
    places_path = Path(open_run(run).latest_document("places")["path"])
    document = json.loads((Path(run) / places_path).read_text(encoding="utf-8"))
    document["places"].append(run_far)
    (Path(run) / places_path).write_text(json.dumps(document), encoding="utf-8")

    _, envelope = _run(capsys, "query-places", "--run", run)

    data = envelope["data"]
    assert (data["matched"], data["listed"]) == (count + 1, MAX_REPORTED_ITEMS)
    names = [p["name"] for p in data["places"]]
    assert "Far off, first" not in names and names[0] == "Shop 1"
    # Every match is counted, the one the cut dropped included.
    assert data["breakdown"] == [{"tag": "shop=supermarket", "count": count + 1}]
    assert "By tag: shop=supermarket" in envelope["message"]
    assert [p["at_km"] for p in data["places"]] == sorted(p["at_km"] for p in data["places"])


def test_query_places_from_a_point_lists_each_places_detour(capsys, tmp_path, single_day_gpx):
    run = _searched_run(
        capsys,
        tmp_path,
        single_day_gpx,
        [
            _found("Dino", 47.97, category="supplies", osm_id=1, offset_m=690.0),
            _found("Rabat", 48.08, category="supplies", osm_id=2, offset_m=430.0),
            _found("Out of range", 52.0, category="supplies", osm_id=3, offset_m=10.0),
        ],
        {"supplies": 1500.0},
    )

    _, envelope = _run(capsys, "query-places", "--run", run, "--at-km", "48", "--within-km", "2")

    data = envelope["data"]
    assert [p["name"] for p in data["places"]] == ["Dino", "Rabat"]
    # Out and back at the flat speed, a straight line (D-86): 2 x 0.69 km / 16 km/h.
    assert [p["detour_min"] for p in data["places"]] == [5.2, 3.2]
    assert data["detour_speed_kmh"] == 16.0
    assert (data["filters"]["from_km"], data["filters"]["to_km"]) == (46.0, 50.0)


def test_query_places_refuses_a_point_and_a_stretch_together(capsys, tmp_path, single_day_gpx):
    run = _searched_run(capsys, tmp_path, single_day_gpx, [], {"supplies": 1500.0})

    _, both = _run(
        capsys,
        "query-places",
        "--run",
        run,
        "--at-km",
        "48",
        "--within-km",
        "2",
        "--from-km",
        "40",
    )
    _, alone = _run(capsys, "query-places", "--run", run, "--at-km", "48")

    assert _issue_codes(both) == {"query_point_and_stretch"}
    assert _issue_codes(alone) == {"query_point_needs_reach"}


def test_query_places_refuses_a_category_that_does_not_exist(capsys, tmp_path, single_day_gpx):
    run = _searched_run(capsys, tmp_path, single_day_gpx, [], {"supplies": 1500.0})

    code, envelope = _run(capsys, "query-places", "--run", run, "--category", "shops")

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"unknown_category"}


def _sourced_readings(tmp_path, source_ids: list[str]) -> str:
    return _readings(
        tmp_path,
        [
            {
                "field": "mandatory_stops",
                "line": "Zamek Grodno",
                "name": "Zamek Grodno",
                "kind": "attraction",
                "minutes": 45,
                "minutes_source_ids": source_ids,
            },
            {
                "field": "mandatory_stops",
                "line": "Biedronka",
                "name": "Biedronka",
                "kind": "resupply",
            },
        ],
    )


def test_sourced_minutes_citing_an_id_the_run_does_not_hold_are_refused(
    capsys, tmp_path, single_day_gpx
):
    """minutes_origin: source rests on a record the run holds (D-68, D-90)."""
    run = _grodno_run(capsys, tmp_path, single_day_gpx)

    code, envelope = _run(
        capsys, "resolve-stops", _sourced_readings(tmp_path, ["web-zamek-1"]), "--run", run
    )

    assert code != EXIT_OK
    issue = _issue(envelope, "minutes_source_not_recorded")
    assert issue["detail"]["readings"] == [{"line": "Zamek Grodno", "source_ids": ["web-zamek-1"]}]
    assert open_run(run).latest_document("stop-candidates") is None


def test_sourced_minutes_citing_a_recorded_id_are_resolved(capsys, tmp_path, single_day_gpx):
    run = _grodno_run(capsys, tmp_path, single_day_gpx)

    code, envelope = _run(
        capsys, "resolve-stops", _sourced_readings(tmp_path, ["osm-attraction-1"]), "--run", run
    )

    assert code == EXIT_OK, envelope
    assert "minutes_source_not_recorded" not in _issue_codes(envelope)


@pytest.mark.parametrize(
    ("third", "found", "status"),
    [("places", 3, "ok"), ("empty", 1, "empty"), (504, None, "failed")],
)
def test_an_empty_then_504_is_retried_then_believed_or_failed(
    capsys, tmp_path, monkeypatch, third, found, status
):
    """D-20, D-21: route 2's second food query, answered empty and then 504."""
    gpx = REPO_ROOT / "example" / "single-day-alt.gpx"
    points = load_track(gpx).points

    def body(*nodes: tuple[int, Point]) -> str:
        return json.dumps(
            {
                "elements": [
                    {
                        "type": "node",
                        "id": osm_id,
                        "lat": point.lat,
                        "lon": point.lon,
                        "tags": {"amenity": "restaurant", "name": f"Bar {osm_id}"},
                    }
                    for osm_id, point in nodes
                ]
            }
        )

    empty = body()
    # A 504 on every retry fails the query (D-11); otherwise the retry answers.
    later = (
        [empty, 504, 504, 504, 504]
        if third == 504
        else [empty, 504, empty if third == "empty" else body((2, points[-20]), (3, points[-1]))]
    )
    food: list[str] = []
    real_fetch = overpass.fetch

    def transport(endpoint: str, query: str) -> str:
        if '"restaurant"' not in query:
            return empty
        if query not in food:
            food.append(query)
        if food.index(query) == 0:
            return body((1, points[0]))
        answer = later.pop(0)
        if answer == 504:
            raise urllib.error.HTTPError("https://example.invalid", 504, "Timeout", {}, None)
        return answer

    def offline(endpoint, query, **kwargs):
        return real_fetch(
            endpoint, query, **{**kwargs, "transport": transport, "sleep": lambda _: None}
        )

    monkeypatch.setattr("gpx_to_trip.overpass.fetch", offline)
    run = _new_run(capsys, tmp_path)
    cache = tmp_path / "cache"

    _, envelope = _run(
        capsys, "find-places-along-route", str(gpx), "--run", run, "--cache-dir", str(cache)
    )

    assert len(food) == 2
    assert envelope["data"]["categories"]["food"]["found"] == found
    first, second = _places_events(run, "food")
    assert first["attempts"] == [{"outcome": "ok"}]
    assert second["status"] == status
    assert [attempt["outcome"] for attempt in second["attempts"]] == (
        ["empty"] + ["failed"] * 4 if status == "failed" else ["empty", "failed", status]
    )
    assert not later
    assert second["attempts"][1]["error"] == "HTTP 504"
    stored = FileCache(cache).get(DEFAULT_ENDPOINT, food[1])
    assert (stored is None) == (status == "failed")
    if status == "failed":
        assert envelope["data"]["categories"]["food"]["status"] == "failed"


# --- D-100: discovery answered from recordings -----------------------------------

RECORDINGS = FIXTURES / "recordings"


def _one_day_run(capsys, tmp_path, track: str) -> str:
    """A run whose request searches what a one-day closing run searched, no rider words."""
    run = _new_run(capsys, tmp_path)
    request = TripRequest(
        title="Replay", track=f"example/{track}.gpx", days=1, default_start_time="09:00"
    )
    open_run(run).write_revision(
        "request-record",
        RequestRecord(request=request, source="test").model_dump(mode="json"),
        directory="input",
    )
    return run


@pytest.fixture
def no_network(monkeypatch):
    """Any request that reaches the HTTP call fails the test."""

    def refused(*args, **kwargs):
        raise AssertionError("a request was sent")

    monkeypatch.setattr(overpass.urllib.request, "urlopen", refused)


def test_a_query_with_no_recording_is_recording_missing_and_sends_nothing(
    capsys, tmp_path, monkeypatch, no_network
):
    run = _one_day_run(capsys, tmp_path, "single-day")
    monkeypatch.setenv("GPX_TO_TRIP_RECORDINGS", str(tmp_path / "empty"))

    code, envelope = _run(
        capsys, "find-places-along-route", str(REPO_ROOT / "example/single-day.gpx"), "--run", run
    )

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"recording_missing"}  # not places_query_failed
    assert "The request was not sent" in envelope["message"]
    assert open_run(run).latest_document("places") is None


def _recordings_copy(tmp_path, route: str) -> Path:
    copy = tmp_path / "recordings"
    copy.mkdir()
    for path in (RECORDINGS / route).glob("*.json"):
        (copy / path.name).write_bytes(path.read_bytes())
    return copy


def _recording_of(directory: Path, category: str) -> Path:
    """The recording of a category's first chunk, by the tag its query names."""
    tags = {"food": '"amenity"="restaurant"'}
    return next(
        path
        for path in sorted(directory.glob("*.json"))
        if tags[category] in json.loads(path.read_text())["key"]
    )


def test_a_recorded_504_then_an_answer_is_retried_and_the_category_answers(
    capsys, tmp_path, monkeypatch, no_network
):
    recordings = _recordings_copy(tmp_path, "single-day")
    path = _recording_of(recordings, "food")
    recorded = json.loads(path.read_text())
    recorded["attempts"] = [{"status": 504}, *recorded["attempts"]]
    path.write_text(json.dumps(recorded))
    run = _one_day_run(capsys, tmp_path, "single-day")
    monkeypatch.setenv("GPX_TO_TRIP_RECORDINGS", str(recordings))

    code, envelope = _run(
        capsys, "find-places-along-route", str(REPO_ROOT / "example/single-day.gpx"), "--run", run
    )

    assert code == EXIT_OK, envelope
    queries = {e["category"]: e for e in _events(run) if e["kind"] == "overpass_query"}
    assert queries["food"]["attempts"] == [
        {"outcome": "failed", "error": "HTTP 504"},
        {"outcome": "ok"},
    ]
    assert queries["food"]["status"] == "ok" and not queries["food"]["cached"]
    assert envelope["data"]["categories"]["food"]["status"] == "ok"


def test_an_unconfirmable_empty_recording_is_a_miss_not_a_confirmed_zero(
    capsys, tmp_path, monkeypatch, no_network
):
    recordings = _recordings_copy(tmp_path, "single-day")
    path = _recording_of(recordings, "food")  # the first queried
    recorded = json.loads(path.read_text())
    body = json.loads(recorded["attempts"][0]["body"])
    body["elements"] = []
    recorded["attempts"] = [{**recorded["attempts"][0], "body": json.dumps(body)}]
    path.write_text(json.dumps(recorded))
    run = _one_day_run(capsys, tmp_path, "single-day")
    monkeypatch.setenv("GPX_TO_TRIP_RECORDINGS", str(recordings))

    code, envelope = _run(
        capsys, "find-places-along-route", str(REPO_ROOT / "example/single-day.gpx"), "--run", run
    )

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"recording_missing"}


@pytest.mark.parametrize("route", ["single-day", "single-day-alt"])
def test_each_routes_discovery_replays_from_its_recordings_through_a_subprocess(
    capsys, tmp_path, route
):
    """The way a planner runs the CLI: a child process, the recordings named by the environment."""
    run = _one_day_run(capsys, tmp_path, route)
    recordings = RECORDINGS / route
    # Nothing may leave: a request that escaped the replay would meet no proxy.
    env = {
        **os.environ,
        "GPX_TO_TRIP_RECORDINGS": str(recordings),
        "http_proxy": "http://127.0.0.1:9",
        "https_proxy": "http://127.0.0.1:9",
    }
    cli = Path(sys.executable).parent / "gpx-to-trip"

    done = subprocess.run(
        [str(cli), "find-places-along-route", f"example/{route}.gpx", "--run", run],
        capture_output=True,
        text=True,
        env=env,
        cwd=REPO_ROOT,
        check=False,
    )

    envelope = json.loads(done.stdout)
    assert done.returncode == EXIT_OK, envelope
    searched = {
        name: entry
        for name, entry in envelope["data"]["categories"].items()
        if entry["status"] != "not_searched"
    }
    assert searched and all(
        entry["status"] == "ok" and entry["found"] for entry in searched.values()
    )
    events = _events(run)
    queries = [e for e in events if e["kind"] == "overpass_query"]
    assert len(queries) == len(list(recordings.glob("*.json")))
    assert all(e["attempts"] == [{"outcome": "ok"}] and not e["cached"] for e in queries)
    (call,) = [e for e in events if e.get("command") == "find-places-along-route"]
    assert call["replayed"] == str(recordings)
    # Each source keeps the time its answer was fetched, never the replay's (R-05).
    fetched = {
        datetime.fromisoformat(attempt["fetched_at"])
        for path in recordings.glob("*.json")
        for attempt in json.loads(path.read_text())["attempts"]
    }
    sources = json.loads(Path(envelope["data"]["detail"]["sources"]).read_text())
    assert {datetime.fromisoformat(source["retrieved_at"]) for source in sources} == fetched
