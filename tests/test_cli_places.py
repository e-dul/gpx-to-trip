"""Tests for find-places-along-route and match-stops.

The Overpass responses are recorded fixtures, so the suite stays offline.
"""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from cli_helpers import (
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

from gpx_to_trip.geo import Point
from gpx_to_trip.models import (
    Source,
)
from gpx_to_trip.overpass import DEFAULT_ENDPOINT, OverpassError
from gpx_to_trip.overpass_cache import FileCache
from gpx_to_trip.result import EXIT_CHECKS_FAILED, EXIT_INPUT_ERROR, EXIT_OK
from gpx_to_trip.runs import open_run

# --- find-places-along-route -------------------------------------------------


OVERPASS_FIXTURES = Path(__file__).parent / "fixtures" / "overpass"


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


def _category_in(query: str, category: str) -> bool:
    markers = {"water": "drinking_water", "overnight": "guest_house"}
    return markers[category] in query


def test_find_places_summarises_what_is_near_the_route(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    _fake_overpass(monkeypatch)
    run = _new_run(capsys, tmp_path)

    code, envelope = _run(
        capsys,
        "find-places-along-route",
        str(multi_day_gpx),
        "--run",
        run,
        "--categories",
        "water,overnight",
    )

    assert code == EXIT_OK
    data = envelope["data"]
    assert set(data["categories"]) == {"water", "overnight"}
    assert data["categories"]["water"]["found"] == 2
    assert data["categories"]["water"]["radius_m"] == 400.0
    assert data["detail"]["count"] == 4
    # The place list itself is in the artifact, not the response.
    assert "places" not in data


def test_find_places_writes_its_evidence_into_the_run(capsys, tmp_path, multi_day_gpx, monkeypatch):
    """The query and the raw answer are kept, not only our parsing of them."""
    _fake_overpass(monkeypatch)
    run = _new_run(capsys, tmp_path)
    _run(
        capsys, "find-places-along-route", str(multi_day_gpx), "--run", run, "--categories", "water"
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
    run = _new_run(capsys, tmp_path)
    _, envelope = _run(
        capsys,
        "find-places-along-route",
        str(multi_day_gpx),
        "--run",
        run,
        "--categories",
        "water,overnight",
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
    run = _new_run(capsys, tmp_path)
    _, envelope = _run(
        capsys,
        "find-places-along-route",
        str(multi_day_gpx),
        "--run",
        run,
        "--categories",
        "water,overnight",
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
    run = _new_run(capsys, tmp_path)
    _run(
        capsys, "find-places-along-route", str(multi_day_gpx), "--run", run, "--categories", "water"
    )

    _, closed = _run(capsys, "close-run", "--run", run, "--status", "abandoned")
    assert "places/places-001.json" in closed["data"]["artifacts"]
    assert "places/sources-001.json" in closed["data"]["artifacts"]


def test_a_failed_category_is_unknown_and_the_rest_still_answer(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    """One lost query must not read as an empty stretch of road."""
    _fake_overpass(monkeypatch, fail={"overnight"})
    run = _new_run(capsys, tmp_path)

    code, envelope = _run(
        capsys,
        "find-places-along-route",
        str(multi_day_gpx),
        "--run",
        run,
        "--categories",
        "water,overnight",
    )

    assert code == EXIT_OK
    assert envelope["status"] == "warning"
    assert envelope["data"]["categories"]["overnight"]["found"] is None
    assert envelope["data"]["categories"]["water"]["found"] == 2
    assert _issue(envelope, "places_query_failed")["detail"]["category"] == "overnight"
    assert "Not retrieved: overnight" in envelope["message"]


def test_every_category_failing_is_an_input_error(capsys, tmp_path, multi_day_gpx, monkeypatch):
    """A survey that found nothing because the service was down is not a survey."""
    _fake_overpass(monkeypatch, fail={"water", "overnight"})
    run = _new_run(capsys, tmp_path)

    code, envelope = _run(
        capsys,
        "find-places-along-route",
        str(multi_day_gpx),
        "--run",
        run,
        "--categories",
        "water,overnight",
    )

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"overpass_unreachable"}


def test_nothing_found_is_reported_as_a_negative_search_result(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    empty = (OVERPASS_FIXTURES / "empty.json").read_text(encoding="utf-8")
    _fake_overpass(monkeypatch, bodies={"water": empty})
    run = _new_run(capsys, tmp_path)

    code, envelope = _run(
        capsys, "find-places-along-route", str(multi_day_gpx), "--run", run, "--categories", "water"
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
    run = _new_run(capsys, tmp_path)

    code, envelope = _run(
        capsys,
        "find-places-along-route",
        str(multi_day_gpx),
        "--run",
        run,
        "--categories",
        "water",
        "--gap-warning-km",
        "20",
    )

    assert code == EXIT_OK
    gap = _issue(envelope, "long_service_gap")
    assert gap["severity"] == "warning"
    assert gap["detail"]["length_km"] > 20
    assert "km with no water found" in gap["message"]
    # Only water was searched, so nothing can be said to cover the stretch —
    # and that is stated rather than left as a gap that reads as emptiness.
    assert gap["detail"]["covered_by"] == []
    assert "No other category searched holds anything in it either." in gap["message"]


def test_a_gap_warning_names_the_categories_that_cover_the_stretch(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    """Warning about a dry stretch past a supermarket is the fault (D-35)."""
    _fake_overpass(monkeypatch)
    run = _new_run(capsys, tmp_path)

    _, envelope = _run(
        capsys,
        "find-places-along-route",
        str(multi_day_gpx),
        "--run",
        run,
        "--categories",
        "water,overnight",
        "--gap-warning-km",
        "20",
    )

    gap = next(
        issue
        for issue in envelope["issues"]
        if issue["code"] == "long_service_gap" and issue["detail"]["category"] == "water"
    )
    covering = {entry["category"] for entry in gap["detail"]["covered_by"]}
    assert "overnight" in covering
    assert "The stretch does hold overnight" in gap["message"]
    assert "off the track" in gap["message"]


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
        "--categories",
        "food",
    )

    sources = json.loads((Path(run) / "places" / "sources-001.json").read_text(encoding="utf-8"))
    titles = {source["title"] for source in sources}
    assert titles == {
        "Restaurants, cafes, bars, pubs and takeaways, within 1.2 km of the route (OpenStreetMap)"
    }
    assert "OpenStreetMap food data" not in " ".join(titles)
    assert sources[0]["claim"].startswith("Restaurants, cafes, bars, pubs and takeaways")


def test_radius_can_be_overridden_per_category(capsys, tmp_path, multi_day_gpx, monkeypatch):
    _fake_overpass(monkeypatch)
    run = _new_run(capsys, tmp_path)

    _, envelope = _run(
        capsys,
        "find-places-along-route",
        str(multi_day_gpx),
        "--run",
        run,
        "--categories",
        "water",
        "--radius",
        "water=1500",
    )

    assert envelope["data"]["categories"]["water"]["radius_m"] == 1500.0
    query = (Path(run) / "places" / "query-water-1-001.overpassql").read_text(encoding="utf-8")
    assert "around:1500" in query


def test_an_unknown_category_is_an_input_error(capsys, tmp_path, multi_day_gpx):
    run = _new_run(capsys, tmp_path)
    code, envelope = _run(
        capsys,
        "find-places-along-route",
        str(multi_day_gpx),
        "--run",
        run,
        "--categories",
        "unicorns",
    )

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_input"}


def test_a_radius_override_for_an_unsearched_category_is_rejected(capsys, tmp_path, multi_day_gpx):
    run = _new_run(capsys, tmp_path)
    code, _ = _run(
        capsys,
        "find-places-along-route",
        str(multi_day_gpx),
        "--run",
        run,
        "--categories",
        "water",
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
    run = _new_run(capsys, tmp_path)

    code, envelope = _run(
        capsys, "find-places-along-route", str(multi_day_gpx), "--run", run, "--categories", "water"
    )

    assert code == EXIT_OK
    reported = envelope["data"]["route_bins"]
    assert reported["bin_km"] == 1.0
    table = json.loads(Path(reported["path"]).read_text(encoding="utf-8"))
    assert table["categories"]["water"]["found"] == 2
    assert sum(b["counts"]["water"] for b in table["bins"]) == 2
    first = table["bins"][0]
    assert {"ascent_m", "counts"} <= set(first)
    # Discovery runs before the request, so it times nothing (slice 7e task 14).
    assert "riding_min" not in first and "assumptions" not in table


def test_the_route_table_leaves_the_route_steps_profile_alone(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    """L-09 one step out: the terrain is recomputed, not written into §2's file."""
    _fake_overpass(monkeypatch)
    run = _new_run(capsys, tmp_path)
    _run(capsys, "inspect-route", str(multi_day_gpx), "--run", run)
    profile = next((Path(run) / "route").glob("profile-*.json"))
    before = profile.read_text(encoding="utf-8")

    _run(
        capsys, "find-places-along-route", str(multi_day_gpx), "--run", run, "--categories", "water"
    )

    assert profile.read_text(encoding="utf-8") == before
    table = next((Path(run) / "places").glob("route-bins-*.json"))
    terrain = json.loads(table.read_text(encoding="utf-8"))
    measured = json.loads(before)
    assert terrain["ascent_threshold_m"] == measured["ascent_threshold_m"]
    assert [b["ascent_m"] for b in terrain["bins"]] == [b["ascent_m"] for b in measured["bins"]]


def test_a_track_without_elevation_says_why_there_is_no_route_table(capsys, tmp_path, monkeypatch):
    """Counts with no terrain would be half a table presented as a whole one."""
    _fake_overpass(monkeypatch)
    flat = tmp_path / "no-elevation.gpx"
    flat.write_text(
        '<?xml version="1.0"?><gpx version="1.1" creator="t"><trk><trkseg>'
        + "".join(f'<trkpt lat="{49.0 + i * 0.01:.4f}" lon="20.0"></trkpt>' for i in range(40))
        + "</trkseg></trk></gpx>",
        encoding="utf-8",
    )
    run = _new_run(capsys, tmp_path)

    code, envelope = _run(
        capsys, "find-places-along-route", str(flat), "--run", run, "--categories", "water"
    )

    assert code == EXIT_OK
    assert envelope["data"]["route_bins"] is None
    assert _issue(envelope, "route_bins_without_elevation")["severity"] == "info"
    assert not list((Path(run) / "places").glob("route-bins-*.json"))


def test_a_second_search_is_its_own_pass_and_destroys_nothing(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    """D-22 lifted: a pass is a numbered call, so the refusal has nothing to prevent.

    L-09 was that the second search replaced the first one's query, raw answer
    and positioned candidates in place. Numbering the pass removes the
    collision instead of forbidding the call, and both answers stay readable
    with the parameters that produced each in its row.
    """
    _fake_overpass(monkeypatch)
    run = _new_run(capsys, tmp_path)
    args = ("find-places-along-route", str(multi_day_gpx), "--run", run, "--categories", "water")
    _run(capsys, *args)
    first = (Path(run) / "places" / "places-001.json").read_text(encoding="utf-8")

    code, envelope = _run(capsys, *args, "--gap-warning-km", "12")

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
    assert sorted(path.name for path in (Path(run) / "places").glob("raw-*")) == sorted(
        f"raw-water-{chunk}-{number:03d}.json" for chunk in chunks for number in (1, 2)
    )
    assert rows[1]["derived_from"] == [
        entry
        for chunk in chunks
        for entry in (
            f"places/query-water-{chunk}-002.overpassql",
            f"places/raw-water-{chunk}-002.json",
        )
    ]


def test_long_routes_are_queried_in_chunks(capsys, tmp_path, multi_day_gpx, monkeypatch):
    """One request per category per chunk, so a timeout costs one stretch."""
    calls = _fake_overpass(monkeypatch)
    run = _new_run(capsys, tmp_path)
    _run(
        capsys,
        "find-places-along-route",
        str(multi_day_gpx),
        "--run",
        run,
        "--categories",
        "water",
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
    run = _new_run(capsys, tmp_path)

    code, envelope = _run(
        capsys, "find-places-along-route", str(multi_day_gpx), "--run", run, "--categories", "water"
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
    run = _new_run(capsys, tmp_path)

    _, envelope = _run(
        capsys, "find-places-along-route", str(multi_day_gpx), "--run", run, "--categories", "water"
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
    run = _new_run(capsys, tmp_path)
    _, envelope = _run(
        capsys,
        "find-places-along-route",
        str(multi_day_gpx),
        "--run",
        run,
        "--categories",
        "water,overnight",
    )

    route_km = envelope["data"]["length_km"]
    events = [event for event in _events(run) if event["kind"] == "overpass_query"]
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


def _places_events(run: str) -> list[dict]:
    return [event for event in _events(run) if event["kind"] == "overpass_query"]


def _find_water(capsys, run: str, gpx, *extra: str) -> dict:
    _, envelope = _run(
        capsys,
        "find-places-along-route",
        str(gpx),
        "--run",
        run,
        "--categories",
        "water",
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
    run = _new_run(capsys, tmp_path)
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
    run = _new_run(capsys, tmp_path)

    first = _find_water(capsys, run, multi_day_gpx)
    sent = len(calls)
    second = _find_water(capsys, run, multi_day_gpx)

    assert sent > 0
    assert len(calls) == sent, "the repeated call reached the endpoint again"
    # Apart from which pass wrote them: a second call is its own pass (7d-1),
    # so the paths differ by design while the answer must not.
    assert _without_pass_paths(second["data"]) == _without_pass_paths(first["data"]), (
        "a hit and a miss must answer the same"
    )

    events = _places_events(run)
    assert [event["cached"] for event in events] == [False] * sent + [True] * sent
    assert all(event["status"] == "ok" for event in events)


def test_a_cache_hit_is_logged_with_the_entrys_age(capsys, tmp_path, multi_day_gpx, monkeypatch):
    """Without the age the log shows a two-millisecond Overpass query.

    That is what would make the recorded cost of a category meaningless.
    """
    _fake_overpass(monkeypatch)
    run = _new_run(capsys, tmp_path)
    _find_water(capsys, run, multi_day_gpx)

    fetched_at = datetime.now(UTC) - timedelta(days=4)
    cache = FileCache(tmp_path / ".cache" / "overpass")
    query = (Path(run) / "places" / "query-water-1-001.overpassql").read_text(encoding="utf-8")
    body = (Path(run) / "places" / "raw-water-1-001.json").read_text(encoding="utf-8")
    cache.put(DEFAULT_ENDPOINT, query, body, empty=False, now=fetched_at)

    _find_water(capsys, run, multi_day_gpx)

    # The seeded entry is chunk 1's; the later chunks were cached by the first
    # call moments ago and would report an age of nearly nothing.
    hit = next(e for e in _places_events(run) if e["cached"] and e["chunk"] == 1)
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
    run = _new_run(capsys, tmp_path)
    _find_water(capsys, run, multi_day_gpx)

    # Inside the entry's usable life: an older one would correctly be a miss.
    fetched_at = datetime.now(UTC) - timedelta(days=11)
    cache = FileCache(tmp_path / ".cache" / "overpass")
    query = (Path(run) / "places" / "query-water-1-001.overpassql").read_text(encoding="utf-8")
    body = (Path(run) / "places" / "raw-water-1-001.json").read_text(encoding="utf-8")
    cache.put(DEFAULT_ENDPOINT, query, body, empty=False, now=fetched_at)

    _find_water(capsys, run, multi_day_gpx)

    # The second call is its own pass, so its register is the newest one.
    newest = max((Path(run) / "places").glob("sources-*.json"))
    sources = json.loads(newest.read_text(encoding="utf-8"))
    retrieved = Source.model_validate(sources[0]).retrieved_at
    assert retrieved == fetched_at


def test_no_cache_queries_every_time_and_stores_nothing(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    calls = _fake_overpass(monkeypatch)
    run = _new_run(capsys, tmp_path)

    _find_water(capsys, run, multi_day_gpx, "--no-cache")
    sent = len(calls)
    _find_water(capsys, run, multi_day_gpx, "--no-cache")

    assert len(calls) == sent * 2
    assert not (tmp_path / ".cache").exists()
    assert all(event["cached"] is False for event in _places_events(run))


def test_refresh_replaces_what_the_cache_held(capsys, tmp_path, multi_day_gpx, monkeypatch):
    calls = _fake_overpass(monkeypatch)
    run = _new_run(capsys, tmp_path)

    _find_water(capsys, run, multi_day_gpx)
    sent = len(calls)
    _find_water(capsys, run, multi_day_gpx, "--refresh")

    assert len(calls) == sent * 2
    assert all(event["cached"] is False for event in _places_events(run))


def test_a_failed_query_is_logged_and_not_cached(capsys, tmp_path, multi_day_gpx, monkeypatch):
    calls = _fake_overpass(monkeypatch, fail={"water"})
    run = _new_run(capsys, tmp_path)

    _find_water(capsys, run, multi_day_gpx)
    sent = len(calls)
    _find_water(capsys, run, multi_day_gpx)

    assert len(calls) == sent * 2, "a stored failure would make an outage permanent"
    assert [event["status"] for event in _places_events(run)] == ["failed", "failed"]
    assert _places_events(run)[0]["error"]


def test_a_rejected_partial_answer_is_logged_with_what_was_discarded(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    """The log is what says whether truncated answers happen, and how large they are."""
    from gpx_to_trip.overpass import OverpassIncomplete

    def truncated(endpoint, query, **kwargs):
        raise OverpassIncomplete("runtime error: Query run out of memory", 7)

    monkeypatch.setattr("gpx_to_trip.overpass.fetch", truncated)
    run = _new_run(capsys, tmp_path)

    _find_water(capsys, run, multi_day_gpx)

    event = _places_events(run)[0]
    assert event["status"] == "failed"
    assert event["remark"] == "runtime error: Query run out of memory"
    assert event["rejected_elements"] == 7
    assert "7 elements was rejected" in event["error"]


def test_an_ordinary_failure_carries_no_remark_fields(capsys, tmp_path, multi_day_gpx, monkeypatch):
    _fake_overpass(monkeypatch, fail={"water"})
    run = _new_run(capsys, tmp_path)

    _find_water(capsys, run, multi_day_gpx)

    event = _places_events(run)[0]
    assert "remark" not in event and "rejected_elements" not in event


def test_a_cache_dir_can_be_given(capsys, tmp_path, multi_day_gpx, monkeypatch):
    _fake_overpass(monkeypatch)
    run = _new_run(capsys, tmp_path)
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
    the way a real pass writes one (7d-1).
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


def test_a_matched_stop_still_says_what_placed_it(capsys, tmp_path, single_day_gpx):
    """Found at a cafe does not say why the break is here at all."""
    run = _searched_run(
        capsys,
        tmp_path,
        single_day_gpx,
        [_found("Dom pod twierdza", 22.0, offset_m=100.0)],
        {"food": 1200.0},
    )
    day = _day_response(capsys, single_day_gpx, run, tmp_path)

    _, envelope = _run(capsys, "match-stops", str(day), "--run", run)

    meal = next(stop for stop in envelope["data"]["stops"] if stop["kind"] == "meal")
    assert meal["derived"] is False
    assert meal["notes"].startswith("Placed at the 2.0 h riding mark")
    assert "the rule did not read" in meal["notes"]
    assert "Found in the food search" in meal["notes"]


def test_a_matched_stop_records_the_weight_that_chose_it(capsys, tmp_path, single_day_gpx):
    """At equal cost the roofed place wins, and says what made it win (D-32)."""
    run = _searched_run(
        capsys,
        tmp_path,
        single_day_gpx,
        [
            _found(
                None, 10.536, offset_m=47.1, category="rest", osm_id=1, tags={"amenity": "shelter"}
            ),
            _found(
                None,
                10.536,
                offset_m=43.2,
                category="rest",
                osm_id=2,
                tags={"tourism": "picnic_site"},
            ),
        ],
        {"rest": 600.0},
    )
    day = _day_response(capsys, single_day_gpx, run, tmp_path)

    _, envelope = _run(capsys, "match-stops", str(day), "--run", run)

    rest = next(stop for stop in envelope["data"]["stops"] if stop["kind"] == "rest")
    assert "Shelter" in rest["name"]
    assert "weighted by 1.50 for being roofed" in rest["notes"]
    # The rule itself is in the artifact, so the weight is recorded and not
    # left to be inferred from the choice.
    assert envelope["data"]["matching"]["candidate_weights"]["roofed"] == pytest.approx(0.5)


def _merged_file(run: str, *references: tuple[int, str], sourced: bool = True) -> Path:
    """A merged-candidates file in the run, as merge-research would write it."""
    directory = Path(run) / "workers"
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "merged-candidates-1.json"
    path.write_text(
        json.dumps(
            {
                "version": 1,
                "candidates": [
                    {
                        "osm_type": "node",
                        "osm_id": osm_id,
                        "name": name,
                        "findings": [
                            {
                                "worker": "research-sights",
                                "task": "Sights worth the detour",
                                "name_as_returned": name,
                                "source_ids": ["s1"] if sourced else [],
                                "notes": "Open 09:00-17:00 on the ride date.",
                            }
                        ],
                    }
                    for osm_id, name in references
                ],
            }
        ),
        encoding="utf-8",
    )
    return path


def test_research_chooses_between_two_reachable_places(capsys, tmp_path, single_day_gpx):
    """The dearer of two reachable candidates wins on what research established."""
    run = _searched_run(
        capsys,
        tmp_path,
        single_day_gpx,
        [
            _found("Cafe Ratusz", 22.1, offset_m=200.0, osm_id=11),
            _found("Bar Mleczny", 22.0, offset_m=190.0, osm_id=12),
        ],
        {"food": 1200.0},
    )
    merged = _merged_file(run, (11, "Cafe Ratusz"))
    day = _day_response(capsys, single_day_gpx, run, tmp_path)

    _, envelope = _run(capsys, "match-stops", str(day), "--run", run)

    meal = next(stop for stop in envelope["data"]["stops"] if stop["kind"] == "meal")
    assert meal["name"] == "Cafe Ratusz"
    assert "researched" in meal["notes"]
    assert "bought it no reach" in meal["notes"]
    research = envelope["data"]["matching"]["research"]
    assert research["merged_candidates"] == str(merged)
    assert research["counted"] == ["node/11"]
    assert research["weighed_matches"] == [{"stop": 1, "place": "Cafe Ratusz"}]


def test_research_cannot_make_a_place_reachable(capsys, tmp_path, single_day_gpx):
    """A researched cafe off-route is still off-route (D-31, D-32)."""
    run = _searched_run(
        capsys,
        tmp_path,
        single_day_gpx,
        [_found("Cafe Ratusz", 22.0, offset_m=3000.0, osm_id=11)],
        {"food": 3200.0},
    )
    _merged_file(run, (11, "Cafe Ratusz"))
    day = _day_response(capsys, single_day_gpx, run, tmp_path)

    _, envelope = _run(capsys, "match-stops", str(day), "--run", run)

    meal = next(stop for stop in envelope["data"]["stops"] if stop["kind"] == "meal")
    assert meal["derived"] is True
    assert meal["search"]["nearest"][0]["name"] == "Cafe Ratusz"
    assert envelope["data"]["matching"]["research"]["weighed_matches"] == []


def test_a_finding_citing_nothing_earns_no_weight(capsys, tmp_path, single_day_gpx):
    """A claim with no record behind it established nothing checkable (D-17)."""
    run = _searched_run(
        capsys,
        tmp_path,
        single_day_gpx,
        [
            _found("Cafe Ratusz", 22.1, offset_m=200.0, osm_id=11),
            _found("Bar Mleczny", 22.0, offset_m=190.0, osm_id=12),
        ],
        {"food": 1200.0},
    )
    _merged_file(run, (11, "Cafe Ratusz"), sourced=False)
    day = _day_response(capsys, single_day_gpx, run, tmp_path)

    _, envelope = _run(capsys, "match-stops", str(day), "--run", run)

    meal = next(stop for stop in envelope["data"]["stops"] if stop["kind"] == "meal")
    assert meal["name"] == "Bar Mleczny"
    research = envelope["data"]["matching"]["research"]
    assert research["counted"] == []
    assert research["findings_without_a_source"] == ["Cafe Ratusz"]


def test_a_run_without_research_says_the_weight_was_not_exercised(capsys, tmp_path, single_day_gpx):
    run = _searched_run(
        capsys,
        tmp_path,
        single_day_gpx,
        [_found("Bar Mleczny", 22.0, offset_m=190.0, osm_id=12)],
        {"food": 1200.0},
    )
    day = _day_response(capsys, single_day_gpx, run, tmp_path)

    _, envelope = _run(capsys, "match-stops", str(day), "--run", run)

    research = envelope["data"]["matching"]["research"]
    assert research["merged_candidates"] is None
    assert research["counted"] == []
    assert research["weighed_matches"] == []


def test_an_area_window_is_scored_by_what_is_in_it(capsys, tmp_path, single_day_gpx):
    """The second use of the same weight: a busy stretch is not a good one."""
    run = _searched_run(
        capsys,
        tmp_path,
        single_day_gpx,
        [
            _found(
                f"Monument {index}",
                0.1 + index * 0.01,
                offset_m=20.0,
                category="attraction",
                osm_id=index,
                tags={"wikidata": f"Q{index}"},
            )
            for index in range(8)
        ],
        {"attraction": 2500.0},
    )
    _write_bins(run)

    _, envelope = _run(capsys, "propose-areas", "--category", "attraction", "--run", run)

    area = envelope["data"]["areas"][0]
    # Named and documented: 1 + 0.5 + 0.25 each, so eight of them score 14.
    assert area["span"]["count"] == 8
    assert area["weight"] == pytest.approx(14.0)
    assert envelope["data"]["rule"]["candidate_weights"]["documented"] == pytest.approx(0.25)


def test_an_area_window_weighs_research_too(capsys, tmp_path, single_day_gpx):
    """One weight, used at both places a candidate is weighed (D-32)."""
    run = _searched_run(
        capsys,
        tmp_path,
        single_day_gpx,
        [
            _found(
                f"Monument {index}",
                0.1 + index * 0.01,
                offset_m=20.0,
                category="attraction",
                osm_id=index,
                tags={"wikidata": f"Q{index}"},
            )
            for index in range(8)
        ],
        {"attraction": 2500.0},
    )
    _write_bins(run)
    _merged_file(run, (3, "Monument 3"))

    _, envelope = _run(capsys, "propose-areas", "--category", "attraction", "--run", run)

    area = envelope["data"]["areas"][0]
    # Seven at 1.75 and the researched one at 2.25: 14 before, 14.5 now.
    assert area["weight"] == pytest.approx(14.5)
    assert envelope["data"]["rule"]["research"]["counted"] == ["node/3"]


def test_an_area_window_says_when_its_score_is_only_a_count(capsys, tmp_path, single_day_gpx):
    """An unweighted score is not presented as a weighted one."""
    run = _new_run(capsys, tmp_path)
    _write_bins(run)

    _, envelope = _run(capsys, "propose-areas", "--category", "attraction", "--run", run)

    assert "window_score_is_unweighted" in _issue_codes(envelope)
    assert envelope["data"]["rule"]["candidate_weights"] is None
    assert envelope["data"]["areas"][0]["weight"] == pytest.approx(8.0)


def test_a_matched_stop_becomes_the_place_and_keeps_its_duration(capsys, tmp_path, single_day_gpx):
    """The whole transition at once: no longer derived, sourced, repositioned.

    The duration is the one thing matching must not touch. A-12's budget is
    fixed, so a match that lengthened the stop would inflate the day every time
    it succeeded.
    """
    run = _searched_run(
        capsys,
        tmp_path,
        single_day_gpx,
        [_found("Dom pod twierdza", 21.887, offset_m=170.0)],
        {"food": 1200.0},
    )
    day = _day_response(capsys, single_day_gpx, run, tmp_path)
    _, before = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "08:00",
        "--gpx",
        str(single_day_gpx),
        "--run",
        run,
    )
    meal = next(stop for stop in before["data"]["stops"] if stop["kind"] == "meal")

    code, envelope = _run(capsys, "match-stops", str(day), "--run", run)

    assert code == EXIT_OK
    matched = next(stop for stop in envelope["data"]["stops"] if stop["kind"] == "meal")
    assert matched["name"] == "Dom pod twierdza"
    assert matched["derived"] is False
    assert matched["source_ids"] == ["osm-food-1"]
    assert matched["at_km"] == pytest.approx(21.887)
    assert matched["duration_min"] == pytest.approx(meal["duration_min"])
    assert "search" not in matched


def test_an_unmatched_stop_says_what_was_searched_for(capsys, tmp_path, single_day_gpx):
    """Not "nothing was looked up here", which is untrue once a run has searched."""
    run = _searched_run(capsys, tmp_path, single_day_gpx, [_found("Cafe", 50.0)], {"food": 1200.0})
    day = _day_response(capsys, single_day_gpx, run, tmp_path)

    _, envelope = _run(capsys, "match-stops", str(day), "--run", run)

    rest = next(stop for stop in envelope["data"]["stops"] if stop["kind"] == "rest")
    assert rest["derived"] is True
    search = rest["search"]
    assert search["categories"] == ["food"]
    # The three target categories this run never queried are named as such,
    # because the negative result does not cover them.
    assert set(search["not_searched"]) == {"rest", "supplies", "attraction"}
    assert search["radius_m"] == {"food": 1200.0}
    assert search["nearest"][0]["name"] == "Cafe"
    assert "stop_has_no_place_in_reach" in _issue_codes(envelope)


def test_an_unmatched_stop_says_why_in_cost_terms(capsys, tmp_path, single_day_gpx):
    """A refusal is readable in the terms the rule decides on (D-31)."""
    run = _searched_run(capsys, tmp_path, single_day_gpx, [_found("Cafe", 50.0)], {"food": 1200.0})
    day = _day_response(capsys, single_day_gpx, run, tmp_path)

    _, envelope = _run(capsys, "match-stops", str(day), "--run", run)

    rest = next(stop for stop in envelope["data"]["stops"] if stop["kind"] == "rest")
    search = rest["search"]
    assert search["reach_budget_m"] == pytest.approx(1000.0)
    assert search["along_route_cost_weight"] == pytest.approx(0.2)
    assert search["offset_cost_weight"] == pytest.approx(2.0)
    nearest = search["nearest"][0]
    # 50 km away with no offset: the cost says so, and it is what the budget
    # was weighed against rather than a distance a reader has to re-weigh.
    assert nearest["reach_cost_m"] > search["reach_budget_m"]
    issue = _issue(envelope, "stop_has_no_place_in_reach")
    assert issue["detail"]["reach_budget_m"] == pytest.approx(1000.0)
    assert issue["detail"]["cheapest_cost_m"] == pytest.approx(nearest["reach_cost_m"], rel=1e-3)
    assert "may spend" in issue["message"]


def test_a_matched_stop_is_repositioned_in_the_day(capsys, tmp_path, single_day_gpx):
    """A stop at a place is at the place, so the riding time it follows moves too."""
    run = _searched_run(
        capsys,
        tmp_path,
        single_day_gpx,
        [_found("Dom pod twierdza", 22.6, offset_m=170.0)],
        {"food": 1200.0},
    )
    day = _day_response(capsys, single_day_gpx, run, tmp_path)

    _, envelope = _run(capsys, "match-stops", str(day), "--run", run)

    meal = next(stop for stop in envelope["data"]["stops"] if stop["kind"] == "meal")
    assert meal["at_km"] == pytest.approx(22.6)
    assert meal["after_h"] > 2.0


def test_the_matched_day_is_written_beside_the_plan(capsys, tmp_path, single_day_gpx):
    run = _searched_run(
        capsys,
        tmp_path,
        single_day_gpx,
        [_found("Dom pod twierdza", 21.887, offset_m=170.0)],
        {"food": 1200.0},
    )
    day = _day_response(capsys, single_day_gpx, run, tmp_path)

    _, envelope = _run(capsys, "match-stops", str(day), "--run", run)

    artifact = Path(run) / "plans" / "stops-day-1-001.json"
    assert artifact.exists()
    assert envelope["data"]["artifact"] == str(artifact)
    written = json.loads(artifact.read_text(encoding="utf-8"))
    assert written["stops"] == envelope["data"]["stops"]
    assert written["matching"]["reach_budget_m"] == pytest.approx(1000.0)


def test_a_rematch_keeps_the_evidence_of_the_first_match(capsys, tmp_path, single_day_gpx):
    """Four parameters: in the document and the row, and the artifact is numbered."""
    run = _searched_run(
        capsys,
        tmp_path,
        single_day_gpx,
        [_found("Dom pod twierdza", 21.887, offset_m=170.0)],
        {"food": 1200.0},
    )
    day = _day_response(capsys, single_day_gpx, run, tmp_path)

    _run(capsys, "match-stops", str(day), "--run", run)
    _, envelope = _run(
        capsys,
        "match-stops",
        str(day),
        "--run",
        run,
        "--reach-budget-m",
        "200",
        "--date",
        "2026-11-12",
        "--target",
        "meal=food",
    )

    assert envelope["data"]["match"] == 2
    assert envelope["data"]["artifact"].endswith("plans/stops-day-1-002.json")
    first = json.loads((Path(run) / "plans" / "stops-day-1-001.json").read_text(encoding="utf-8"))
    # The first match's own evidence: the place it took inside the wider budget.
    assert first["matching"]["reach_budget_m"] == pytest.approx(1000.0)
    assert first["matching"]["matched"] == 1
    rows = [
        row
        for row in json.loads((Path(run) / "manifest.json").read_text(encoding="utf-8"))[
            "documents"
        ]
        if row["kind"] == "stops"
    ]
    assert [row["parameters"]["reach_budget_m"] for row in rows] == [1000.0, 200.0]
    assert [row["parameters"]["date"] for row in rows] == [None, "2026-11-12"]
    assert [row["parameters"]["target"] for row in rows] == [None, ["meal=food"]]
    assert rows[1]["derived_from"] == ["places/places-001.json"]


def test_matching_a_run_that_never_searched_is_refused(capsys, tmp_path, single_day_gpx):
    """Matching cannot invent what was never looked for, and says so."""
    run = _new_run(capsys, tmp_path)
    day = _day_response(capsys, single_day_gpx, run, tmp_path)

    code, envelope = _run(capsys, "match-stops", str(day), "--run", run)

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"places_unreadable"}


def test_an_unknown_target_category_is_refused(capsys, tmp_path, single_day_gpx):
    run = _searched_run(capsys, tmp_path, single_day_gpx, [_found("Cafe", 21.9)], {"food": 1200.0})
    day = _day_response(capsys, single_day_gpx, run, tmp_path)

    code, envelope = _run(
        capsys, "match-stops", str(day), "--run", run, "--target", "meal=cafeteria"
    )

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"stop_target_invalid"}


# --- one call places every stop (D-40) ---------------------------------------


def test_a_decided_stop_is_placed_in_the_same_call_as_the_derived_ones(
    capsys, tmp_path, single_day_gpx
):
    """The visit a decision placed carries the figures the breaks around it do."""
    run = _searched_run(
        capsys,
        tmp_path,
        single_day_gpx,
        [
            _found("Dom pod twierdza", 22.0, offset_m=100.0),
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
    day = _day_response(capsys, single_day_gpx, run, tmp_path)
    visit = _write(
        tmp_path / "visit.json",
        {
            "stops": [
                {
                    "kind": "attraction",
                    "name": "Fort Ostrog",
                    "duration_min": 40,
                    "at_km": 30.0,
                    "derived": False,
                    "source_ids": ["osm-node-77", "w-sights-1"],
                    "notes": "Taken on the sights worker's finding.",
                }
            ]
        },
    )

    _, envelope = _run(capsys, "match-stops", str(day), "--run", run, "--stop", visit)

    stops = envelope["data"]["stops"]
    fort = next(stop for stop in stops if stop["name"] == "Fort Ostrog")
    assert fort["placement"]["placed_by"] == "decision"
    assert fort["placement"]["reach_cost_m"] == pytest.approx(360.0)
    assert fort["placement"]["within_budget"] is True
    assert fort["duration_min"] == 40
    assert "reported here, not applied" in fort["notes"]
    # And the derived breaks still carry theirs, from the same call.
    meal = next(stop for stop in stops if stop["kind"] == "meal")
    assert meal["placement"]["placed_by"] == "rule"
    assert envelope["data"]["matching"]["decided"][0]["document"] == visit


def test_a_rider_named_natural_feature_is_placed_on_the_feature(capsys, tmp_path, single_day_gpx):
    """Pass 2's reservoir: "next stop lake in Bielawa ~20min".

    The run then held no water body at all, and the only object near the
    reservoir that could be positioned was a campsite 15 m off the track, which
    established nothing about it -- day 1 stayed provisional on exactly that.
    What was missing is the category: with the reservoir in the run, the stop
    the rider stated cites it and ``place_decided`` positions the stop on the
    feature itself, with the reach cost the campsite's placement never had.
    """
    run = _searched_run(
        capsys,
        tmp_path,
        single_day_gpx,
        [
            _found("Dom pod twierdza", 22.0, offset_m=100.0),
            _found(
                "Bielawa Camping Sudety",
                39.744,
                offset_m=15.0,
                category="overnight",
                osm_id=6119436832,
                tags={"tourism": "camp_site"},
            ),
            # A way, as a water body is mapped: its position is the feature's
            # centre, 300 m off the track here.
            {
                **_found(
                    "Zbiornik Sudety",
                    39.9,
                    offset_m=300.0,
                    category="natural",
                    osm_id=5150,
                    tags={"landuse": "reservoir", "name": "Zbiornik Sudety"},
                ),
                "osm_type": "way",
            },
        ],
        {"food": 1200.0, "overnight": 4000.0, "natural": 2500.0},
    )
    day = _day_response(capsys, single_day_gpx, run, tmp_path)
    stated = _write(
        tmp_path / "lake.json",
        {
            "stops": [
                {
                    "kind": "attraction",
                    "name": "lake in Bielawa",
                    "duration_min": 20,
                    "at_km": 39.744,
                    "derived": False,
                    "source_ids": ["osm-way-5150"],
                    "notes": "The rider named it; the run holds the reservoir.",
                }
            ]
        },
    )

    _, envelope = _run(capsys, "match-stops", str(day), "--run", run, "--stop", stated)

    lake = next(stop for stop in envelope["data"]["stops"] if stop["duration_min"] == 20)
    # The stop is now on the reservoir rather than on the campsite beside it,
    # and it carries the arithmetic the decision was made without.
    assert lake["at_km"] == pytest.approx(39.9)
    assert lake["placement"]["placed_by"] == "decision"
    assert lake["placement"]["reach_cost_m"] == pytest.approx(600.0 + 2 * 15.0, rel=0.2)
    assert lake["placement"].get("unknown") is None
    assert "osm-natural-1" in lake["source_ids"]


def test_a_stop_document_with_no_stops_is_refused(capsys, tmp_path, single_day_gpx):
    """A document carrying nothing to place is an input error, not an empty pass."""
    run = _searched_run(
        capsys,
        tmp_path,
        single_day_gpx,
        [_found("Dom pod twierdza", 22.0, offset_m=100.0)],
        {"food": 1200.0},
    )
    day = _day_response(capsys, single_day_gpx, run, tmp_path)
    empty = _write(tmp_path / "empty.json", {"note": "nothing here"})

    code, envelope = _run(capsys, "match-stops", str(day), "--run", run, "--stop", empty)

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"stop_document_has_no_stops"}


def test_the_run_s_own_mapped_hours_are_read_at_the_arrival(capsys, tmp_path, single_day_gpx):
    """The slice-6 fault end to end: the midday meal no longer goes to a shut place."""
    run = _searched_run(
        capsys,
        tmp_path,
        single_day_gpx,
        [
            _found(
                "Restauracja",
                21.9,
                offset_m=20.0,
                osm_id=11,
                tags={"opening_hours": "Mo-Th off; Fr-Sa 16:00-24:00; Su 16:00-22:00"},
            ),
            _found("Bar Mleczny", 21.9, offset_m=25.0, osm_id=12),
        ],
        {"food": 1200.0},
    )
    day = _day_response(capsys, single_day_gpx, run, tmp_path)

    _, envelope = _run(capsys, "match-stops", str(day), "--run", run, "--date", "2026-11-05")

    meal = next(stop for stop in envelope["data"]["stops"] if stop["kind"] == "meal")
    assert meal["name"] == "Bar Mleczny"
    assert envelope["data"]["matching"]["hours"]["date"] == "2026-11-05"
    assert "stop_place_mapped_shut_on_arrival" not in _issue_codes(envelope)


def test_a_stop_that_can_only_take_a_place_mapped_shut_says_so(capsys, tmp_path, single_day_gpx):
    """The weight orders; where there is nothing to order, the warning is the answer."""
    run = _searched_run(
        capsys,
        tmp_path,
        single_day_gpx,
        [
            _found(
                "Restauracja",
                21.9,
                offset_m=20.0,
                osm_id=11,
                tags={"opening_hours": "Mo-Th off; Fr-Sa 16:00-24:00; Su 16:00-22:00"},
            )
        ],
        {"food": 1200.0},
    )
    day = _day_response(capsys, single_day_gpx, run, tmp_path)

    _, envelope = _run(capsys, "match-stops", str(day), "--run", run, "--date", "2026-11-05")

    meal = next(stop for stop in envelope["data"]["stops"] if stop["kind"] == "meal")
    assert meal["name"] == "Restauracja"
    assert meal["placement"]["hours"]["reading"] == "shut"
    assert "stop_place_mapped_shut_on_arrival" in _issue_codes(envelope)
    assert "may be wrong" in meal["notes"]


def test_without_a_date_a_weekday_value_is_unknown_in_the_artifact(
    capsys, tmp_path, single_day_gpx
):
    """No date, no reading: a value selecting by weekday is not guessed at."""
    run = _searched_run(
        capsys,
        tmp_path,
        single_day_gpx,
        [
            _found(
                "Restauracja",
                21.9,
                offset_m=20.0,
                osm_id=11,
                tags={"opening_hours": "Mo-Th off; Fr-Sa 16:00-24:00"},
            )
        ],
        {"food": 1200.0},
    )
    day = _day_response(capsys, single_day_gpx, run, tmp_path)

    _, envelope = _run(capsys, "match-stops", str(day), "--run", run)

    meal = next(stop for stop in envelope["data"]["stops"] if stop["kind"] == "meal")
    assert meal["placement"]["hours"]["reading"] == "unknown"
    assert envelope["data"]["matching"]["hours"]["date"] is None
    assert "stop_place_mapped_shut_on_arrival" not in _issue_codes(envelope)


def test_a_date_that_is_not_a_date_is_refused(capsys, tmp_path, single_day_gpx):
    run = _searched_run(
        capsys,
        tmp_path,
        single_day_gpx,
        [_found("Dom pod twierdza", 22.0, offset_m=100.0)],
        {"food": 1200.0},
    )
    day = _day_response(capsys, single_day_gpx, run, tmp_path)

    code, envelope = _run(capsys, "match-stops", str(day), "--run", run, "--date", "next Friday")

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"date_invalid"}


def test_an_addition_moves_a_later_stop_across_an_opening_boundary(
    capsys, tmp_path, single_day_gpx
):
    """P1 end to end: the minutes a visit spends are minutes the meal arrives after.

    The pass-1 scenario. The same day, the same place, the same mapped hours;
    the only difference is a two-hour visit the rider took before it, and the
    answer to "is it open when I get there" flips. Without counting the
    addition the meal reads open at 10:14, which is an hour the rider passes
    well before (D-38).
    """
    places = [
        _found(
            "Restauracja",
            21.9,
            offset_m=20.0,
            osm_id=11,
            tags={"opening_hours": "09:00-11:00"},
        )
    ]
    visit = _write(
        tmp_path / "visit.json",
        {
            "stops": [
                {
                    "kind": "attraction",
                    "name": "Fort",
                    "duration_min": 120.0,
                    "at_km": 11.0,
                    "notes": "The rider asked for it.",
                }
            ]
        },
    )

    without = _searched_run(capsys, tmp_path / "a", single_day_gpx, places, {"food": 1200.0})
    day = _day_response(capsys, single_day_gpx, without, tmp_path / "a")
    _, open_at_arrival = _run(
        capsys, "match-stops", str(day), "--run", without, "--date", "2026-11-05"
    )

    with_visit = _searched_run(capsys, tmp_path / "b", single_day_gpx, places, {"food": 1200.0})
    _, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "08:00",
        "--gpx",
        str(single_day_gpx),
        "--run",
        with_visit,
        "--stop-addition",
        visit,
    )
    day_with_visit = tmp_path / "day-with-visit.json"
    day_with_visit.write_text(json.dumps(envelope), encoding="utf-8")
    _, shut_at_arrival = _run(
        capsys, "match-stops", str(day_with_visit), "--run", with_visit, "--date", "2026-11-05"
    )

    def _meal(response: dict) -> dict:
        return next(stop for stop in response["data"]["stops"] if stop["kind"] == "meal")

    assert _meal(open_at_arrival)["placement"]["hours"]["reading"] == "open"
    assert _meal(shut_at_arrival)["placement"]["hours"]["reading"] == "shut"
    assert "stop_place_mapped_shut_on_arrival" in _issue_codes(shut_at_arrival)


def test_a_day_whose_stops_the_rider_stated_is_placed(capsys, tmp_path, single_day_gpx):
    """P2: a rider who decided his whole day still gets D-40's arithmetic.

    The pass-2 scenario. The day was given --stop-minutes, so the rule derives
    no stops; every stop arrives as a document. Refusing the call cost that day
    its reach costs, its candidate weights and the reading of mapped hours
    against the hour of arrival.
    """
    run = _searched_run(
        capsys,
        tmp_path,
        single_day_gpx,
        [
            _found(
                "Restauracja",
                21.9,
                offset_m=20.0,
                osm_id=11,
                tags={"opening_hours": "09:00-11:00", "name": "Restauracja"},
            )
        ],
        {"food": 1200.0},
    )
    _, day = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "08:00",
        "--gpx",
        str(single_day_gpx),
        "--stop-minutes",
        "45",
        "--run",
        run,
    )
    assert day["data"]["stops"] == []
    day_path = _write(tmp_path / "day.json", day)
    stop = _write(
        tmp_path / "stops.json",
        {
            "stops": [
                {
                    "kind": "meal",
                    "name": "Restauracja",
                    "duration_min": 45.0,
                    "at_km": 21.9,
                    "osm_type": "node",
                    "osm_id": 11,
                    "notes": "The rider named it.",
                }
            ]
        },
    )

    code, envelope = _run(
        capsys, "match-stops", day_path, "--run", run, "--stop", stop, "--date", "2026-11-05"
    )

    assert code == EXIT_OK
    placement = envelope["data"]["stops"][0]["placement"]
    assert placement["placed_by"] == "decision"
    assert placement["reach_cost_m"] > 0
    assert placement["reach_budget_m"] > 0
    assert placement["weight"]["value"] >= 1.0
    # Read at the hour the rider reaches km 21.9, which is what makes the
    # answer about this day rather than about the place in general.
    assert placement["hours"]["reading"] == "open"
    assert placement["hours"]["checked_at"] == "Thu 2026-11-05 10:00"
    assert "No stop was placed by the rule" in envelope["message"]


def test_a_call_with_nothing_to_place_is_still_refused(capsys, tmp_path, single_day_gpx):
    """The refusal P2 narrowed, kept for the case it was right about."""
    run = _searched_run(capsys, tmp_path, single_day_gpx, [], {"food": 1200.0})
    _, day = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "08:00",
        "--gpx",
        str(single_day_gpx),
        "--stop-minutes",
        "0",
        "--run",
        run,
    )
    day_path = _write(tmp_path / "empty-day.json", day)

    code, envelope = _run(capsys, "match-stops", day_path, "--run", run)

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"day_has_no_stops"}


def test_every_placed_stop_carries_a_buffer_free_arrival(capsys, tmp_path, single_day_gpx):
    """P3: the figure pass 2 had to estimate by hand now exists in the run."""
    run = _searched_run(
        capsys,
        tmp_path,
        single_day_gpx,
        [_found("Bar Mleczny", 21.9, offset_m=25.0, osm_id=12)],
        {"food": 1200.0},
    )
    _, day = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "08:00",
        "--buffer-hours",
        "0.75",
        "--gpx",
        str(single_day_gpx),
        "--run",
        run,
    )
    day_path = _write(tmp_path / "day.json", day)

    _, envelope = _run(capsys, "match-stops", day_path, "--run", run)

    stops = envelope["data"]["stops"]
    assert all(stop["arrival"] for stop in stops)
    # The first break falls at the one-hour riding mark of an 08:00 start, so
    # it is reached at 09:00 — the 45-minute buffer is not in it, and the
    # day's own finish_time is where that buffer appears.
    first = min(stops, key=lambda stop: stop["at_km"])
    assert first["arrival"] == "09:00"
    assert day["data"]["buffer_h"] == 0.75
    assert day["data"]["finish_time"] == "14:35"


# --- resolve-stops and save-stop-candidates (D-55, slice 7e task 4) ------------


def _save_request(capsys, tmp_path, run: str, mandatory: list[str], name: str = "record") -> str:
    request = {
        "title": "Bardo to Swidnica",
        "track": "example/single-day.gpx",
        "default_start_time": "08:00",
        "mandatory_stops": mandatory,
    }
    stated = {"default_start_time": "eight in the morning"}
    if mandatory:
        stated["mandatory_stops"] = "I want to see " + " and ".join(mandatory)
    path = _write(
        tmp_path / f"{name}.json",
        {"request": request, "stated": stated, "source": "conversation with the rider"},
    )
    code, envelope = _run(capsys, "save-request", path, "--run", run)
    assert code == EXIT_OK, envelope
    return envelope["data"]["path"]


def _readings(tmp_path, readings: list[dict], name: str = "readings") -> str:
    return _write(tmp_path / f"{name}.json", {"readings": readings})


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


def test_resolve_stops_refuses_a_misquoted_line_and_writes_nothing(
    capsys, tmp_path, single_day_gpx
):
    run = _grodno_run(capsys, tmp_path, single_day_gpx)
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
    assert _issue_codes(envelope) == {"stop_line_not_in_request", "mandatory_stop_unread"}
    assert open_run(run).latest_document("stop-candidates") is None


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


def test_save_stop_candidates_refuses_a_place_the_pass_does_not_hold(
    capsys, tmp_path, single_day_gpx
):
    run = _grodno_run(capsys, tmp_path, single_day_gpx)
    _, resolved = _resolve(capsys, tmp_path, run)
    draft, _ = _edited_draft(tmp_path, resolved, 999)

    _, envelope = _run(capsys, "save-stop-candidates", draft, "--run", run)

    assert _issue_codes(envelope) == {"stop_place_not_in_pass"}
    assert open_run(run).latest_document("stop-candidates")["number"] == 1
