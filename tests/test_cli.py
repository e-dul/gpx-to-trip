"""Tests for the command line interface.

These exercise the contract an agent harness relies on: one JSON object on
stdout in the response envelope, and an exit code that distinguishes success,
a bad call, and checks that ran and failed.
"""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime, time, timedelta
from pathlib import Path

import pytest

from gpx_to_trip.cli import _source_provenance, main
from gpx_to_trip.models import (
    MODELS,
    Candidate,
    DailyLimits,
    DayPlan,
    OvernightArea,
    Plan,
    Source,
    TripRequest,
    WorkerResult,
)
from gpx_to_trip.overpass import DEFAULT_ENDPOINT, OverpassError
from gpx_to_trip.overpass_cache import FileCache
from gpx_to_trip.result import EXIT_CHECKS_FAILED, EXIT_INPUT_ERROR, EXIT_OK
from gpx_to_trip.route import SUMMARY_PROFILE_BINS

MINIMAL_GPX = (
    '<?xml version="1.0"?>'
    '<gpx version="1.1" creator="test" xmlns="http://www.topografix.com/GPX/1/1">'
    "<trk><name>Stub</name><trkseg>"
    '<trkpt lat="50.0" lon="16.0"><ele>100</ele></trkpt>'
    '<trkpt lat="50.1" lon="16.0"><ele>110</ele></trkpt>'
    "</trkseg></trk></gpx>"
)


def _run(capsys, *argv: str) -> tuple[int, dict]:
    """Call the CLI and return its exit code and the parsed envelope."""
    code = main(list(argv))
    return code, json.loads(capsys.readouterr().out)


def _run_exiting(capsys, *argv: str) -> tuple[int, dict]:
    """Call the CLI for a path that raises SystemExit, such as an argparse error."""
    with pytest.raises(SystemExit) as excinfo:
        main(list(argv))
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


# --- The envelope itself -----------------------------------------------------


def test_every_response_has_the_same_top_level_shape(capsys, single_day_gpx, tmp_path):
    """One shape whatever the command, so a caller reads the outcome one way."""
    calls = (
        ("inspect-route", str(single_day_gpx)),
        ("evaluate-day", "--start-time", "09:00", "--distance-km", "60"),
        ("export-days", str(single_day_gpx), "--boundaries-km", "10", "--out-dir", str(tmp_path)),
        ("new-run", "--slug", "x", "--runs-dir", str(tmp_path / "runs")),
    )
    for argv in calls:
        _, envelope = _run(capsys, *argv)
        assert set(envelope) == {"status", "command", "message", "data", "issues"}
        assert envelope["status"] in ("ok", "warning", "error")
        assert envelope["command"] == argv[0]
        assert envelope["message"]
        assert isinstance(envelope["issues"], list)


def test_error_responses_use_the_same_shape(capsys, tmp_path):
    _, envelope = _run(capsys, "inspect-route", str(tmp_path / "absent.gpx"))
    assert set(envelope) == {"status", "command", "message", "data", "issues"}
    assert envelope["status"] == "error"
    assert envelope["data"] is None


def test_issue_severities_use_one_vocabulary(capsys, multi_day_gpx):
    _, envelope = _run(capsys, "inspect-route", str(multi_day_gpx))
    for issue in envelope["issues"]:
        assert issue["severity"] in ("info", "warning", "error")
        assert issue["code"]
        assert issue["message"]


def test_message_reports_the_issue_counts(capsys, multi_day_gpx):
    _, envelope = _run(capsys, "inspect-route", str(multi_day_gpx))
    warnings = sum(1 for i in envelope["issues"] if i["severity"] == "warning")
    assert f"{warnings} warning" in envelope["message"]


def test_informational_issues_do_not_raise_the_status(capsys, tmp_path):
    """An info note is reported without implying something is wrong."""
    gpx = tmp_path / "clean.gpx"
    points = "".join(
        f'<trkpt lat="{50 + i / 1000:.4f}" lon="16.0"><ele>{100 + i}</ele></trkpt>'
        for i in range(50)
    )
    gpx.write_text(
        '<?xml version="1.0"?>'
        '<gpx version="1.1" creator="test" xmlns="http://www.topografix.com/GPX/1/1">'
        f"<trk><name>Clean</name><trkseg>{points}</trkseg></trk></gpx>",
        encoding="utf-8",
    )
    code, envelope = _run(capsys, "inspect-route", str(gpx))
    assert code == EXIT_OK
    assert envelope["status"] == "ok"
    assert _issue_codes(envelope) == {"no_point_times", "profile_detail_not_persisted"}


# --- schema ------------------------------------------------------------------


def test_schema_describes_the_request_model(capsys):
    code, envelope = _run(capsys, "schema", "--model", "trip-request")
    assert code == EXIT_OK
    assert envelope["status"] == "ok"
    assert envelope["data"]["class"] == "TripRequest"
    assert envelope["data"]["model"] == "trip-request"
    schema = envelope["data"]["schema"]
    assert set(schema["required"]) == {"title", "track", "default_start_time"}
    assert schema["additionalProperties"] is False
    assert "title" in envelope["message"]


def test_schema_covers_models_beyond_the_request(capsys):
    code, envelope = _run(capsys, "schema", "--model", "worker-result")
    assert code == EXIT_OK
    assert envelope["data"]["class"] == "WorkerResult"


def test_schema_serves_every_registered_model(capsys):
    for name in MODELS:
        code, envelope = _run(capsys, "schema", "--model", name)
        assert code == EXIT_OK, name
        assert envelope["data"]["schema"]["properties"], name


def test_schema_rejects_an_unknown_model(capsys):
    code, envelope = _run_exiting(capsys, "schema", "--model", "nonsense")
    assert code == EXIT_INPUT_ERROR
    assert envelope["status"] == "error"
    assert _issue_codes(envelope) == {"invalid_arguments"}
    assert "trip-request" in envelope["message"]


# --- inspect-route -----------------------------------------------------------


def test_inspect_route_emits_a_summary(capsys, single_day_gpx):
    code, envelope = _run(capsys, "inspect-route", str(single_day_gpx))
    assert code == EXIT_OK
    assert envelope["data"]["name"] == "Bardo-Swidnica"
    assert envelope["data"]["point_count"] == 2189
    assert envelope["data"]["distance_km"] > 0
    assert "Bardo-Swidnica" in envelope["message"]


def test_inspect_route_does_not_duplicate_findings_in_data(capsys, multi_day_gpx):
    _, envelope = _run(capsys, "inspect-route", str(multi_day_gpx))
    assert "findings" not in envelope["data"]
    assert envelope["issues"]


def test_inspect_route_honours_the_ascent_threshold_flag(capsys, single_day_gpx):
    _, noisy = _run(capsys, "inspect-route", str(single_day_gpx), "--ascent-threshold-m", "0")
    _, filtered = _run(capsys, "inspect-route", str(single_day_gpx), "--ascent-threshold-m", "10")
    assert filtered["data"]["ascent_m"] < noisy["data"]["ascent_m"]
    assert filtered["data"]["ascent_threshold_m"] == 10.0


def test_inspect_route_exits_nonzero_on_an_error_finding(capsys, tmp_path):
    """An unusable summary must fail, not be returned as though it were fine."""
    gpx = tmp_path / "stub.gpx"
    gpx.write_text(MINIMAL_GPX, encoding="utf-8")

    code, envelope = _run(capsys, "inspect-route", str(gpx))
    assert code == EXIT_CHECKS_FAILED
    assert envelope["status"] == "error"
    assert _issue(envelope, "too_few_points")["severity"] == "error"


def test_inspect_route_missing_file_is_an_input_error(capsys, tmp_path):
    code, envelope = _run(capsys, "inspect-route", str(tmp_path / "absent.gpx"))
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_gpx"}


def test_inspect_route_unparseable_file_is_an_input_error(capsys, tmp_path):
    bad = tmp_path / "bad.gpx"
    bad.write_text("not xml at all", encoding="utf-8")
    code, envelope = _run(capsys, "inspect-route", str(bad))
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_gpx"}


def test_missing_elevation_is_reported_without_claiming_zero_ascent(capsys, tmp_path):
    gpx = tmp_path / "flat.gpx"
    points = "".join(f'<trkpt lat="{50 + i / 100:.4f}" lon="16.0"></trkpt>' for i in range(20))
    gpx.write_text(
        '<?xml version="1.0"?>'
        '<gpx version="1.1" creator="test" xmlns="http://www.topografix.com/GPX/1/1">'
        f"<trk><name>No elevation</name><trkseg>{points}</trkseg></trk></gpx>",
        encoding="utf-8",
    )
    _, envelope = _run(capsys, "inspect-route", str(gpx))
    assert "no_elevation" in _issue_codes(envelope)
    assert "ascent unknown" in envelope["message"]


# --- inspect-route elevation profile -----------------------------------------


def _new_run(capsys, tmp_path, gpx) -> str:
    _, envelope = _run(capsys, "new-run", "--track", str(gpx), "--runs-dir", str(tmp_path / "runs"))
    return envelope["data"]["path"]


def test_profile_summary_is_in_the_response(capsys, multi_day_gpx):
    _, envelope = _run(capsys, "inspect-route", str(multi_day_gpx))
    profile = envelope["data"]["profile"]

    assert profile["bin_count"] == SUMMARY_PROFILE_BINS
    assert profile["ascent_per_km"] > 0
    assert profile["steepest_bin"]["from_km"] >= 0
    assert "m/km" in envelope["message"]


def test_response_stays_small_with_the_profile(capsys, multi_day_gpx):
    """The response is sized for a model's context; the file holds the detail."""
    _, envelope = _run(capsys, "inspect-route", str(multi_day_gpx))
    assert len(json.dumps(envelope)) < 8000


def test_profile_detail_is_written_into_the_run(capsys, tmp_path, multi_day_gpx):
    run = _new_run(capsys, tmp_path)
    _, envelope = _run(capsys, "inspect-route", str(multi_day_gpx), "--run", run)

    detail = envelope["data"]["profile"]["detail"]
    assert detail["bin_km"] == 1.0
    assert detail["bin_count"] > SUMMARY_PROFILE_BINS
    written = json.loads(Path(detail["path"]).read_text(encoding="utf-8"))
    assert len(written["bins"]) == detail["bin_count"]
    assert written["source_path"].endswith("multi-day.gpx")

    # The full profile sums to the ascent the response reports.
    assert sum(b["ascent_m"] for b in written["bins"]) == pytest.approx(
        envelope["data"]["ascent_m"], abs=0.5
    )

    # The manifest lists artifacts as of the last time it was rewritten, which
    # is when the run closes.
    _, closed = _run(capsys, "close-run", "--run", run, "--status", "complete")
    assert any(a.startswith("route/profile-") for a in closed["data"]["artifacts"])


def test_profile_out_wins_over_the_run_default(capsys, tmp_path, multi_day_gpx):
    run = _new_run(capsys, tmp_path)
    target = tmp_path / "elsewhere" / "profile.json"
    _, envelope = _run(
        capsys, "inspect-route", str(multi_day_gpx), "--run", run, "--profile-out", str(target)
    )

    assert envelope["data"]["profile"]["detail"]["path"] == str(target)
    assert target.is_file()
    assert not (Path(run) / "route").exists()


def test_profile_detail_without_a_destination_is_reported_not_silent(capsys, multi_day_gpx):
    code, envelope = _run(capsys, "inspect-route", str(multi_day_gpx), "--bin-km", "2")

    assert code == EXIT_OK
    issue = _issue(envelope, "profile_detail_not_persisted")
    assert issue["severity"] == "info"
    assert issue["detail"]["bin_km"] == 2.0
    assert envelope["data"]["profile"]["detail"] is None


def test_bin_km_changes_the_saved_resolution(capsys, tmp_path, multi_day_gpx):
    fine = tmp_path / "fine.json"
    coarse = tmp_path / "coarse.json"
    _run(capsys, "inspect-route", str(multi_day_gpx), "--profile-out", str(fine), "--bin-km", "1")
    _run(
        capsys, "inspect-route", str(multi_day_gpx), "--profile-out", str(coarse), "--bin-km", "10"
    )

    assert len(json.loads(fine.read_text())["bins"]) > len(json.loads(coarse.read_text())["bins"])


def test_no_profile_without_elevation(capsys, tmp_path):
    gpx = tmp_path / "flat.gpx"
    points = "".join(f'<trkpt lat="{50 + i / 100:.4f}" lon="16.0"></trkpt>' for i in range(20))
    gpx.write_text(
        '<?xml version="1.0"?>'
        '<gpx version="1.1" creator="test" xmlns="http://www.topografix.com/GPX/1/1">'
        f"<trk><name>No elevation</name><trkseg>{points}</trkseg></trk></gpx>",
        encoding="utf-8",
    )
    _, envelope = _run(capsys, "inspect-route", str(gpx))

    assert envelope["data"]["profile"] is None
    assert envelope["data"]["ascent_m"] is None
    assert "profile_detail_not_persisted" not in _issue_codes(envelope)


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
        (directory / "query-water-1.overpassql")
        .read_text(encoding="utf-8")
        .startswith("[out:json]")
    )
    assert json.loads((directory / "raw-water-1.json").read_text(encoding="utf-8"))["elements"]

    detail = json.loads((directory / "places.json").read_text(encoding="utf-8"))
    assert detail["places"][0]["osm_id"] == 1001
    assert "not a detour distance" in detail["note"]

    sources = json.loads((directory / "sources.json").read_text(encoding="utf-8"))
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
    assert categories["water"]["vertex_spacing_m"] == pytest.approx(300.0)
    assert categories["overnight"]["vertex_spacing_m"] == pytest.approx(3000.0)

    places = Path(run) / "places"
    assert _query_vertices(places / "query-water-1.overpassql") > _query_vertices(
        places / "query-overnight-1.overpassql"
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

    _, closed = _run(capsys, "close-run", "--run", run, "--status", "complete")
    assert "places/places.json" in closed["data"]["artifacts"]
    assert "places/sources.json" in closed["data"]["artifacts"]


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

    sources = json.loads((Path(run) / "places" / "sources.json").read_text(encoding="utf-8"))
    titles = [source["title"] for source in sources]
    assert titles == [
        "Restaurants, cafes, bars, pubs and takeaways, within 1.2 km of the route (OpenStreetMap)"
    ]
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
    query = (Path(run) / "places" / "query-water-1.overpassql").read_text(encoding="utf-8")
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


def test_the_route_table_joins_terrain_counts_and_accrued_stop_time(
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
    assert {"ascent_m", "counts", "riding_min", "rest_min_accrued"} <= set(first)
    assert table["assumptions"]["flat_speed_kmh"] > 0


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


def test_a_second_search_in_one_run_is_refused_before_it_queries(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    """L-09: the second answer must not take the place of the record of the first."""
    calls = _fake_overpass(monkeypatch)
    run = _new_run(capsys, tmp_path)
    args = ("find-places-along-route", str(multi_day_gpx), "--run", run, "--categories", "water")
    _run(capsys, *args)
    queried_once = len(calls)
    first = (Path(run) / "places" / "places.json").read_text(encoding="utf-8")

    code, envelope = _run(capsys, *args)

    assert code == EXIT_INPUT_ERROR
    issue = _issue(envelope, "places_artifacts_exist")
    assert "places/places.json" in issue["detail"]["artifacts"]
    # Refused before the transport, not after: the caller is told it will not
    # finish before the expensive part of the call is spent.
    assert len(calls) == queried_once
    assert (Path(run) / "places" / "places.json").read_text(encoding="utf-8") == first


def test_replacing_places_is_available_when_it_is_asked_for(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    """Re-querying is legitimate; overwriting silently is not."""
    _fake_overpass(monkeypatch)
    run = _new_run(capsys, tmp_path)
    args = ("find-places-along-route", str(multi_day_gpx), "--run", run, "--categories", "water")
    _run(capsys, *args)

    code, envelope = _run(capsys, *args, "--replace-places")

    assert code == EXIT_OK
    assert envelope["data"]["categories"]["water"]["found"] == 2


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

    assert calls.count("water") == 4
    # The duplicate id across chunk corridors is counted once.
    detail = json.loads((Path(run) / "places" / "places.json").read_text(encoding="utf-8"))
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
    _, envelope = _run(capsys, "close-run", "--run", run, "--status", "complete")
    return envelope["data"]["artifacts"]


def test_a_second_identical_call_is_served_from_the_cache(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    """The same track and category twice sends one set of queries, not two."""
    calls = _fake_overpass(monkeypatch)
    run = _new_run(capsys, tmp_path)

    first = _find_water(capsys, run, multi_day_gpx)
    sent = len(calls)
    second = _find_water(capsys, run, multi_day_gpx, "--replace-places")

    assert sent > 0
    assert len(calls) == sent, "the repeated call reached the endpoint again"
    assert second["data"] == first["data"], "a hit and a miss must answer the same"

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
    query = (Path(run) / "places" / "query-water-1.overpassql").read_text(encoding="utf-8")
    body = (Path(run) / "places" / "raw-water-1.json").read_text(encoding="utf-8")
    cache.put(DEFAULT_ENDPOINT, query, body, empty=False, now=fetched_at)

    _find_water(capsys, run, multi_day_gpx, "--replace-places")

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
    query = (Path(run) / "places" / "query-water-1.overpassql").read_text(encoding="utf-8")
    body = (Path(run) / "places" / "raw-water-1.json").read_text(encoding="utf-8")
    cache.put(DEFAULT_ENDPOINT, query, body, empty=False, now=fetched_at)

    _find_water(capsys, run, multi_day_gpx, "--replace-places")

    sources = json.loads((Path(run) / "places" / "sources.json").read_text(encoding="utf-8"))
    retrieved = Source.model_validate(sources[0]).retrieved_at
    assert retrieved == fetched_at


def test_no_cache_queries_every_time_and_stores_nothing(
    capsys, tmp_path, multi_day_gpx, monkeypatch
):
    calls = _fake_overpass(monkeypatch)
    run = _new_run(capsys, tmp_path)

    _find_water(capsys, run, multi_day_gpx, "--no-cache")
    sent = len(calls)
    _find_water(capsys, run, multi_day_gpx, "--no-cache", "--replace-places")

    assert len(calls) == sent * 2
    assert not (tmp_path / ".cache").exists()
    assert all(event["cached"] is False for event in _places_events(run))


def test_refresh_replaces_what_the_cache_held(capsys, tmp_path, multi_day_gpx, monkeypatch):
    calls = _fake_overpass(monkeypatch)
    run = _new_run(capsys, tmp_path)

    _find_water(capsys, run, multi_day_gpx)
    sent = len(calls)
    _find_water(capsys, run, multi_day_gpx, "--refresh", "--replace-places")

    assert len(calls) == sent * 2
    assert all(event["cached"] is False for event in _places_events(run))


def test_a_failed_query_is_logged_and_not_cached(capsys, tmp_path, multi_day_gpx, monkeypatch):
    calls = _fake_overpass(monkeypatch, fail={"water"})
    run = _new_run(capsys, tmp_path)

    _find_water(capsys, run, multi_day_gpx)
    sent = len(calls)
    _find_water(capsys, run, multi_day_gpx, "--replace-places")

    assert len(calls) == sent * 2, "a stored failure would make an outage permanent"
    assert [event["status"] for event in _places_events(run)] == ["failed", "failed"]
    assert _places_events(run)[0]["error"]


def test_a_cache_dir_can_be_given(capsys, tmp_path, multi_day_gpx, monkeypatch):
    _fake_overpass(monkeypatch)
    run = _new_run(capsys, tmp_path)
    elsewhere = tmp_path / "shared-cache"

    _find_water(capsys, run, multi_day_gpx, "--cache-dir", str(elsewhere))

    assert list(elsewhere.rglob("*.json"))
    assert not (tmp_path / ".cache").exists()


# --- evaluate-day ------------------------------------------------------------


def test_evaluate_day_emits_a_schedule(capsys):
    code, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--distance-km",
        "60",
        "--ascent-m",
        "0",
        "--flat-speed-kmh",
        "20",
        "--ascent-penalty-h-per-1000m",
        "0",
        "--buffer-hours",
        "0.5",
        "--stop-minutes",
        "0",
    )
    assert code == EXIT_OK
    assert envelope["status"] == "ok"
    assert envelope["data"]["riding_time_h"] == pytest.approx(3.0)
    assert envelope["data"]["finish_time"] == "12:30"
    assert envelope["data"]["assumptions"]["flat_speed_kmh"] == 20.0
    assert "12:30" in envelope["message"]


def test_evaluate_day_does_not_duplicate_violations_in_data(capsys):
    _, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--distance-km",
        "120",
        "--max-distance-km",
        "90",
    )
    assert "violations" not in envelope["data"]
    assert envelope["issues"]


def test_evaluate_day_without_ascent_reports_it_as_unknown(capsys):
    _, envelope = _run(capsys, "evaluate-day", "--start-time", "09:00", "--distance-km", "60")
    assert envelope["data"]["ascent_known"] is False
    assert envelope["data"]["ascent_m"] is None


def test_evaluate_day_exits_nonzero_on_a_hard_limit_breach(capsys):
    code, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--distance-km",
        "120",
        "--max-distance-km",
        "90",
    )
    assert code == EXIT_CHECKS_FAILED
    assert envelope["status"] == "error"
    breach = _issue(envelope, "max_distance_exceeded")
    assert breach["severity"] == "error"
    assert breach["detail"] == {"limit": 90.0, "actual": 120.0}


def test_evaluate_day_warns_but_succeeds_on_a_preference_breach(capsys):
    """A preference is not a hard limit, so the command still succeeds."""
    code, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--distance-km",
        "80",
        "--preferred-distance-km",
        "70",
    )
    assert code == EXIT_OK
    assert envelope["status"] == "warning"
    assert _issue(envelope, "preferred_distance_exceeded")["severity"] == "warning"


def test_evaluate_day_reports_an_uncheckable_ascent_limit(capsys):
    code, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--distance-km",
        "60",
        "--max-ascent-m",
        "1000",
    )
    assert code == EXIT_OK
    assert envelope["status"] == "warning"
    assert "max_ascent_unverifiable" in _issue_codes(envelope)


def test_evaluate_day_rejects_a_bad_time(capsys):
    code, envelope = _run(capsys, "evaluate-day", "--start-time", "9am", "--distance-km", "10")
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_input"}
    assert "expected HH:MM" in envelope["message"]


def test_evaluate_day_requires_a_start_time(capsys):
    """No default start time is assumed, and the refusal is still JSON."""
    code, envelope = _run_exiting(capsys, "evaluate-day", "--distance-km", "60")
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_arguments"}
    assert "--start-time" in envelope["message"]


def test_finish_past_midnight_is_flagged_in_the_message(capsys):
    _, envelope = _run(capsys, "evaluate-day", "--start-time", "22:00", "--distance-km", "120")
    assert envelope["data"]["finish_date_offset_days"] == 1
    assert "+1 day" in envelope["message"]


# --- evaluate-day from a track -----------------------------------------------


def test_evaluate_day_derives_distance_and_ascent_from_the_track(capsys, single_day_gpx):
    """The figures must match inspect-route's, so no caller has to copy them."""
    _, inspected = _run(capsys, "inspect-route", str(single_day_gpx))
    code, envelope = _run(
        capsys, "evaluate-day", "--start-time", "09:00", "--gpx", str(single_day_gpx)
    )
    assert code == EXIT_OK
    assert envelope["data"]["distance_km"] == pytest.approx(inspected["data"]["distance_km"])
    assert envelope["data"]["ascent_m"] == pytest.approx(inspected["data"]["ascent_m"])
    assert envelope["data"]["ascent_known"] is True


def test_evaluate_day_measures_only_the_requested_span(capsys, multi_day_gpx):
    _, whole = _run(capsys, "evaluate-day", "--start-time", "09:00", "--gpx", str(multi_day_gpx))
    _, part = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--gpx",
        str(multi_day_gpx),
        "--from-km",
        "0",
        "--to-km",
        "60",
    )
    assert part["data"]["distance_km"] == pytest.approx(60, rel=0.05)
    assert part["data"]["distance_km"] < whole["data"]["distance_km"]
    assert part["data"]["ascent_m"] < whole["data"]["ascent_m"]


def test_evaluate_day_records_where_the_figures_came_from(capsys, multi_day_gpx):
    _, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--gpx",
        str(multi_day_gpx),
        "--to-km",
        "60",
    )
    span = envelope["data"]["span"]
    assert span["gpx"].endswith("multi-day.gpx")
    assert span["requested_from_km"] == 0.0
    assert span["requested_to_km"] == 60.0
    assert span["point_count"] > 0
    assert "snaps to the nearest recorded track points" in span["note"]


def test_evaluate_day_without_a_track_records_no_span(capsys):
    _, envelope = _run(capsys, "evaluate-day", "--start-time", "09:00", "--distance-km", "60")
    assert "span" not in envelope["data"]


def test_evaluate_day_on_a_track_without_elevation_does_not_claim_zero_ascent(capsys, tmp_path):
    gpx = tmp_path / "flat.gpx"
    points = "".join(f'<trkpt lat="{50 + i / 100:.4f}" lon="16.0"></trkpt>' for i in range(20))
    gpx.write_text(
        '<?xml version="1.0"?>'
        '<gpx version="1.1" creator="test" xmlns="http://www.topografix.com/GPX/1/1">'
        f"<trk><name>No elevation</name><trkseg>{points}</trkseg></trk></gpx>",
        encoding="utf-8",
    )
    code, envelope = _run(capsys, "evaluate-day", "--start-time", "09:00", "--gpx", str(gpx))
    assert code == EXIT_OK
    assert envelope["data"]["ascent_m"] is None
    assert envelope["data"]["ascent_known"] is False
    assert "no_elevation" in _issue_codes(envelope)
    assert envelope["status"] == "warning"


def test_evaluate_day_rejects_a_track_combined_with_copied_figures(capsys, single_day_gpx):
    """Two sources of truth for the same number would be ambiguous."""
    code, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--gpx",
        str(single_day_gpx),
        "--distance-km",
        "60",
    )
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_input"}
    assert "--distance-km" in envelope["message"]


def test_evaluate_day_rejects_a_span_without_a_track(capsys):
    code, envelope = _run(
        capsys, "evaluate-day", "--start-time", "09:00", "--distance-km", "60", "--to-km", "40"
    )
    assert code == EXIT_INPUT_ERROR
    assert "requires --gpx" in envelope["message"]


def test_evaluate_day_requires_a_track_or_a_distance(capsys):
    code, envelope = _run(capsys, "evaluate-day", "--start-time", "09:00")
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_input"}
    assert "--gpx" in envelope["message"]


def test_evaluate_day_rejects_a_span_past_the_track_length(capsys, single_day_gpx):
    code, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--gpx",
        str(single_day_gpx),
        "--to-km",
        "900",
    )
    assert code == EXIT_INPUT_ERROR
    assert "past the track length" in envelope["message"]


def test_evaluate_day_rejects_an_inverted_span(capsys, single_day_gpx):
    code, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--gpx",
        str(single_day_gpx),
        "--from-km",
        "40",
        "--to-km",
        "10",
    )
    assert code == EXIT_INPUT_ERROR
    assert "must be greater than" in envelope["message"]


def test_evaluate_day_checks_a_derived_span_against_limits(capsys, multi_day_gpx):
    """A hard limit must bite on derived figures exactly as on supplied ones."""
    code, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--gpx",
        str(multi_day_gpx),
        "--max-distance-km",
        "90",
    )
    assert code == EXIT_CHECKS_FAILED
    assert _issue(envelope, "max_distance_exceeded")["severity"] == "error"


# --- export-days -------------------------------------------------------------


def test_export_days_writes_one_file_per_day(capsys, tmp_path, multi_day_gpx):
    out_dir = tmp_path / "exports"
    code, envelope = _run(
        capsys,
        "export-days",
        str(multi_day_gpx),
        "--boundaries-km",
        "60,120",
        "--out-dir",
        str(out_dir),
    )
    assert code == EXIT_OK
    assert envelope["status"] == "ok"
    assert len(envelope["data"]["days"]) == 3
    assert sorted(p.name for p in out_dir.glob("*.gpx")) == [
        "day-1.gpx",
        "day-2.gpx",
        "day-3.gpx",
    ]
    assert "3 day files" in envelope["message"]


def test_exported_days_sum_to_the_track_length(capsys, tmp_path, multi_day_gpx):
    _, envelope = _run(
        capsys,
        "export-days",
        str(multi_day_gpx),
        "--boundaries-km",
        "60,120",
        "--out-dir",
        str(tmp_path / "exports"),
    )
    data = envelope["data"]
    total = sum(day["exported_distance_km"] for day in data["days"])
    assert total == pytest.approx(data["track_length_km"], rel=0.001)


def test_export_days_rejects_a_boundary_past_the_track(capsys, tmp_path, single_day_gpx):
    code, envelope = _run(
        capsys,
        "export-days",
        str(single_day_gpx),
        "--boundaries-km",
        "5000",
        "--out-dir",
        str(tmp_path / "exports"),
    )
    assert code == EXIT_INPUT_ERROR
    assert "past the track length" in envelope["message"]


def test_export_days_rejects_unsorted_boundaries(capsys, tmp_path, multi_day_gpx):
    code, envelope = _run(
        capsys,
        "export-days",
        str(multi_day_gpx),
        "--boundaries-km",
        "120,60",
        "--out-dir",
        str(tmp_path / "exports"),
    )
    assert code == EXIT_INPUT_ERROR
    assert "strictly increasing" in envelope["message"]


def test_export_days_rejects_nonnumeric_boundaries(capsys, tmp_path, multi_day_gpx):
    code, envelope = _run(
        capsys,
        "export-days",
        str(multi_day_gpx),
        "--boundaries-km",
        "sixty",
        "--out-dir",
        str(tmp_path / "exports"),
    )
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_input"}


def test_export_days_reports_an_unwritable_target_as_json(capsys, tmp_path, single_day_gpx):
    """An I/O failure must not escape as a traceback and print no JSON."""
    read_only = tmp_path / "ro"
    read_only.mkdir()
    read_only.chmod(0o500)
    try:
        code, envelope = _run(
            capsys,
            "export-days",
            str(single_day_gpx),
            "--boundaries-km",
            "10",
            "--out-dir",
            str(read_only / "sub"),
        )
        assert code == EXIT_INPUT_ERROR
        assert _issue_codes(envelope) == {"io_error"}
    finally:
        read_only.chmod(0o700)


# --- validate-plan -----------------------------------------------------------


def test_validate_plan_passes_a_sound_plan(capsys, tmp_path):
    path = tmp_path / "plan.json"
    path.write_text(_sound_plan().model_dump_json(indent=2), encoding="utf-8")

    code, envelope = _run(capsys, "validate-plan", str(path))
    assert code == EXIT_OK
    assert envelope["status"] in ("ok", "warning")
    assert "checks passed" in envelope["message"]


def test_validate_plan_reports_every_check_in_data(capsys, tmp_path):
    """The full report stays available; only what needs attention is an issue."""
    path = tmp_path / "plan.json"
    path.write_text(_sound_plan().model_dump_json(indent=2), encoding="utf-8")

    _, envelope = _run(capsys, "validate-plan", str(path))
    codes = {check["code"] for check in envelope["data"]["checks"]}
    assert "explicit_start_times" in codes
    assert len(envelope["data"]["checks"]) > len(envelope["issues"])


def test_validate_plan_data_does_not_carry_a_second_status(capsys, tmp_path):
    """Two status fields in two vocabularies would be free to disagree."""
    path = tmp_path / "plan.json"
    path.write_text(_sound_plan().model_dump_json(indent=2), encoding="utf-8")

    _, envelope = _run(capsys, "validate-plan", str(path))
    assert "status" not in envelope["data"]


def test_validate_plan_exits_nonzero_when_checks_fail(capsys, tmp_path):
    plan = Plan(
        title="Test",
        request=TripRequest(title="Test", track="t.gpx", default_start_time=time(9, 0)),
        days=[DayPlan(day=1, start_km=0, end_km=60, distance_km=60)],
    )
    path = tmp_path / "plan.json"
    path.write_text(plan.model_dump_json(indent=2), encoding="utf-8")

    code, envelope = _run(capsys, "validate-plan", str(path))
    assert code == EXIT_CHECKS_FAILED
    assert envelope["status"] == "error"
    assert _issue(envelope, "explicit_start_times")["severity"] == "error"


def test_validate_plan_reports_a_malformed_plan_as_an_input_error(capsys, tmp_path):
    """A plan that will not parse is a bad call, not a failed check."""
    path = tmp_path / "plan.json"
    path.write_text('{"title": "incomplete"}', encoding="utf-8")

    code, envelope = _run(capsys, "validate-plan", str(path))
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_plan"}
    assert "request" in envelope["message"]


def test_validate_plan_missing_file_is_an_input_error(capsys, tmp_path):
    code, envelope = _run(capsys, "validate-plan", str(tmp_path / "absent.json"))
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"not_found"}


# --- new-run -----------------------------------------------------------------


def test_new_run_creates_a_directory(capsys, tmp_path, example_request_path, multi_day_gpx):
    code, envelope = _run(
        capsys,
        "new-run",
        "--slug",
        "velo-dunajec",
        "--request",
        str(example_request_path),
        "--track",
        str(multi_day_gpx),
        "--runs-dir",
        str(tmp_path / "runs"),
    )
    assert code == EXIT_OK
    assert envelope["data"]["run_id"].endswith("-velo-dunajec")
    assert (tmp_path / "runs" / envelope["data"]["run_id"] / "manifest.json").is_file()
    assert "Created run" in envelope["message"]


def test_new_run_missing_input_is_an_input_error(capsys, tmp_path):
    code, envelope = _run(
        capsys,
        "new-run",
        "--slug",
        "x",
        "--track",
        str(tmp_path / "absent.gpx"),
        "--runs-dir",
        str(tmp_path / "runs"),
    )
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"not_found"}


def test_new_run_names_the_run_after_the_track(capsys, tmp_path, multi_day_gpx):
    code, envelope = _run(
        capsys,
        "new-run",
        "--track",
        str(multi_day_gpx),
        "--runs-dir",
        str(tmp_path / "runs"),
    )
    assert code == EXIT_OK
    assert envelope["data"]["run_id"].endswith("-multi-day")


def test_new_run_without_a_track_needs_a_slug(capsys, tmp_path):
    code, envelope = _run(capsys, "new-run", "--runs-dir", str(tmp_path / "runs"))
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_input"}


# --- the run event log -------------------------------------------------------


def _new_run(capsys, tmp_path, *extra: str) -> str:
    """Create a run and return its path."""
    _, envelope = _run(capsys, "new-run", "--slug", "test", "--runs-dir", str(tmp_path), *extra)
    return envelope["data"]["path"]


def _events(run_path: str) -> list[dict]:
    lines = (Path(run_path) / "events.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def test_new_run_records_its_own_creation(capsys, tmp_path):
    run_path = _new_run(capsys, tmp_path)
    events = _events(run_path)
    assert [event["command"] for event in events] == ["new-run"]


def test_a_call_is_recorded_with_its_arguments_and_cost(capsys, tmp_path, multi_day_gpx):
    run_path = _new_run(capsys, tmp_path)
    code, envelope = _run(capsys, "inspect-route", str(multi_day_gpx), "--run", run_path)
    assert code == EXIT_OK

    event = _events(run_path)[-1]
    assert event["kind"] == "tool_call"
    assert event["command"] == "inspect-route"
    assert event["status"] == envelope["status"]
    assert event["exit_code"] == EXIT_OK
    assert event["duration_ms"] >= 0
    assert event["response_bytes"] > 0
    assert event["args"]["gpx"] == str(multi_day_gpx)
    assert "run" not in event["args"]


def test_a_failed_call_is_recorded_too(capsys, tmp_path):
    """The calls worth reviewing afterwards are the ones that did not work."""
    run_path = _new_run(capsys, tmp_path)
    code, _ = _run(capsys, "inspect-route", str(tmp_path / "absent.gpx"), "--run", run_path)
    assert code == EXIT_INPUT_ERROR

    event = _events(run_path)[-1]
    assert event["status"] == "error"
    assert event["issue_codes"]


def test_validation_is_recorded_with_the_checks_that_failed(capsys, tmp_path):
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(_sound_plan().model_dump_json(indent=2), encoding="utf-8")

    run_path = _new_run(capsys, tmp_path / "runs")
    _run(capsys, "validate-plan", str(plan_path), "--run", run_path)

    event = _events(run_path)[-1]
    assert event["command"] == "validate-plan"
    assert isinstance(event["issue_codes"], list)


def test_a_call_without_a_run_is_simply_unrecorded(capsys, tmp_path, multi_day_gpx):
    code, envelope = _run(capsys, "inspect-route", str(multi_day_gpx))
    assert code == EXIT_OK
    assert "run_log_unwritable" not in _issue_codes(envelope)


def test_an_unwritable_log_warns_but_keeps_the_result(capsys, tmp_path, multi_day_gpx):
    """A mistyped --run must be visible, but must not discard a usable result."""
    code, envelope = _run(
        capsys, "inspect-route", str(multi_day_gpx), "--run", str(tmp_path / "absent-run")
    )
    assert code == EXIT_OK
    assert envelope["status"] == "warning"
    assert "run_log_unwritable" in _issue_codes(envelope)
    assert envelope["data"]["distance_km"] > 0


# --- append-note and close-run -----------------------------------------------


def test_a_note_is_written_and_recorded(capsys, tmp_path):
    run_path = _new_run(capsys, tmp_path)
    code, envelope = _run(
        capsys,
        "append-note",
        "--run",
        run_path,
        "--phase",
        "stages",
        "--text",
        "Rejected a 110 km day 2: the climb pushes it past the limit.",
    )
    assert code == EXIT_OK
    notes = (Path(run_path) / "notes.md").read_text(encoding="utf-8")
    assert "Rejected a 110 km day 2" in notes
    assert envelope["data"]["phase"] == "stages"

    kinds = [event["kind"] for event in _events(run_path)]
    assert "note" in kinds


def test_every_procedure_step_that_produces_notes_has_a_phase(capsys, tmp_path):
    """A step whose phase is missing has nowhere to record what it found."""
    run_path = _new_run(capsys, tmp_path)
    for phase in ("request", "route", "discovery", "stages", "research", "schedule"):
        code, envelope = _run(
            capsys, "append-note", "--run", run_path, "--phase", phase, "--text", f"On {phase}."
        )
        assert code == EXIT_OK
        assert envelope["data"]["phase"] == phase


def test_a_lesson_note_says_it_is_not_yet_promoted(capsys, tmp_path):
    """A lesson that should change how planning works needs a person to promote it."""
    run_path = _new_run(capsys, tmp_path)
    _, envelope = _run(
        capsys,
        "append-note",
        "--run",
        run_path,
        "--phase",
        "lesson",
        "--text",
        "Each day was sound but the trip as a whole had no rest after the climb.",
    )
    assert "lesson_not_yet_promoted" in _issue_codes(envelope)


def test_an_unknown_note_phase_is_rejected(capsys, tmp_path):
    run_path = _new_run(capsys, tmp_path)
    code, envelope = _run_exiting(
        capsys, "append-note", "--run", run_path, "--phase", "whatever", "--text", "x"
    )
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_arguments"}


def test_a_note_needs_a_real_run(capsys, tmp_path):
    code, envelope = _run(
        capsys, "append-note", "--run", str(tmp_path), "--phase", "route", "--text", "x"
    )
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"not_found"}


def test_closing_a_run_marks_the_manifest(capsys, tmp_path):
    run_path = _new_run(capsys, tmp_path)
    code, envelope = _run(capsys, "close-run", "--run", run_path, "--status", "complete")
    assert code == EXIT_OK
    assert envelope["data"]["status"] == "complete"

    manifest = json.loads((Path(run_path) / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["status"] == "complete"
    assert manifest["closed_at"]


# --- parser-level behaviour --------------------------------------------------


def test_unknown_subcommand_is_reported_as_json(capsys):
    code, envelope = _run_exiting(capsys, "not-a-command")
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_arguments"}


def test_usage_errors_name_the_command_the_way_a_result_does(capsys):
    """A caller reading `command` sees one vocabulary whatever the outcome."""
    _, failed = _run_exiting(capsys, "evaluate-day", "--distance-km", "60")
    _, succeeded = _run(capsys, "evaluate-day", "--start-time", "09:00", "--distance-km", "60")
    assert failed["command"] == "evaluate-day"
    assert succeeded["command"] == "evaluate-day"


def test_a_call_naming_no_subcommand_reports_the_program(capsys):
    """There is no subcommand to name, so the program name is the honest answer."""
    _, envelope = _run_exiting(capsys, "not-a-command")
    assert envelope["command"] == "gpx-to-trip"


def test_no_subcommand_is_reported_as_json(capsys):
    code, envelope = _run_exiting(capsys)
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_arguments"}


def test_version_flag_exits_cleanly():
    """--version and --help are argparse's own output, not tool responses."""
    with pytest.raises(SystemExit) as excinfo:
        main(["--version"])
    assert excinfo.value.code == 0


# --- evaluate-day derived rest and meal stops --------------------------------


def test_evaluate_day_derives_stops_when_none_are_stated(capsys, single_day_gpx):
    """A silence about stop time is filled from the rule, not left at zero."""
    _, envelope = _run(
        capsys, "evaluate-day", "--start-time", "09:00", "--gpx", str(single_day_gpx)
    )
    data = envelope["data"]

    assert data["stop_time_h"] > 0
    kinds = [stop["kind"] for stop in data["stops"]]
    assert "rest" in kinds and "meal" in kinds
    assert all(stop["at_km"] is not None for stop in data["stops"])
    assert data["stop_time_h"] == pytest.approx(
        sum(stop["duration_min"] for stop in data["stops"]) / 60.0
    )


def test_derived_stops_exclude_the_final_hour(capsys, single_day_gpx):
    _, envelope = _run(
        capsys, "evaluate-day", "--start-time", "09:00", "--gpx", str(single_day_gpx)
    )
    budget = envelope["data"]["assumptions"]["stop_budget"]

    assert budget["excluded_tail_h"] == pytest.approx(1.0)
    assert budget["counted_time_h"] == pytest.approx(envelope["data"]["riding_time_h"] - 1.0)
    # The track climbs early and descends to the finish, so excluding the last
    # hour must leave less climbing than the day's total.
    assert budget["counted_ascent_m"] < envelope["data"]["ascent_m"]


def test_stated_stop_minutes_suppresses_derivation(capsys, single_day_gpx):
    """A caller who states a budget has decided; nothing is added to it."""
    _, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--gpx",
        str(single_day_gpx),
        "--stop-minutes",
        "0",
    )
    assert envelope["data"]["stop_time_h"] == 0.0
    assert envelope["data"]["stops"] == []
    assert "stated by the caller" in envelope["data"]["assumptions"]["stops"]


def test_derived_stops_report_unknown_climbing(capsys, tmp_path):
    """Unmeasured climbing leaves the surcharge unknown, never zero (D-04)."""
    gpx = tmp_path / "no-elevation.gpx"
    points = "".join(f'<trkpt lat="{50 + i / 100:.4f}" lon="16.0"></trkpt>' for i in range(60))
    gpx.write_text(
        '<?xml version="1.0"?>'
        '<gpx version="1.1" creator="test" xmlns="http://www.topografix.com/GPX/1/1">'
        f"<trk><name>No elevation</name><trkseg>{points}</trkseg></trk></gpx>",
        encoding="utf-8",
    )

    _, envelope = _run(capsys, "evaluate-day", "--start-time", "09:00", "--gpx", str(gpx))
    assert "rest_time_ascent_unverifiable" in _issue_codes(envelope)
    assert envelope["data"]["assumptions"]["stop_budget"]["counted_ascent_m"] is None


# --- save-plan ---------------------------------------------------------------


# --- assemble-day ------------------------------------------------------------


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
            {"kind": "rest", "name": "Rest stop", "duration_min": 20.0, "at_km": 20.0},
            {"kind": "rest", "name": "Second rest", "duration_min": 10.0, "at_km": 40.0},
        ],
    }
    data.update(overrides)
    return {"status": "ok", "command": "evaluate-day", "data": data, "issues": []}


def _write(path: Path, document: dict) -> str:
    path.write_text(json.dumps(document), encoding="utf-8")
    return str(path)


def test_assemble_day_writes_the_day_into_the_run(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    schedule = _write(tmp_path / "schedule.json", _day_schedule())

    code, envelope = _run(capsys, "assemble-day", schedule, "--run", run)

    assert code == EXIT_OK
    written = Path(envelope["data"]["path"])
    assert written.name == "day-1-v1.json"
    assert written.parent.name == "plans"
    day = json.loads(written.read_text(encoding="utf-8"))
    assert day["distance_km"] == 60.0
    assert [stop["name"] for stop in day["stops"]] == ["Rest stop", "Second rest"]
    assert day["schedule"]["finish_time"] == "14:00"


def test_assemble_day_warns_when_an_input_is_not_in_the_run(capsys, tmp_path):
    """A day built from a path the run does not hold records a dead pointer."""
    run = _new_run(capsys, tmp_path)
    schedule = _write(tmp_path / "schedule.json", _day_schedule())
    judgement = _write(tmp_path / "judgement.json", {"provisional": False})

    code, envelope = _run(capsys, "assemble-day", schedule, "--judgement", judgement, "--run", run)

    # The day is still built and saved: this is a warning, not a refusal.
    assert code == EXIT_OK
    assert Path(envelope["data"]["path"]).is_file()
    issue = _issue(envelope, "day_input_outside_the_run")
    assert issue["severity"] == "warning"
    assert {entry["role"] for entry in issue["detail"]["inputs"]} == {"schedule", "judgement"}


def test_assemble_day_is_quiet_when_its_inputs_are_in_the_run(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    plans = Path(run) / "plans"
    plans.mkdir(parents=True, exist_ok=True)
    schedule = _write(plans / "day-1-schedule.json", _day_schedule())
    judgement = _write(plans / "day-1-judgement.json", {"provisional": False})

    _, envelope = _run(capsys, "assemble-day", schedule, "--judgement", judgement, "--run", run)

    assert "day_input_outside_the_run" not in _issue_codes(envelope)


def test_assemble_day_versions_rather_than_overwriting(capsys, tmp_path):
    """A day that was adjusted and the day it replaced are both what happened."""
    run = _new_run(capsys, tmp_path)
    schedule = _write(tmp_path / "schedule.json", _day_schedule())

    _run(capsys, "assemble-day", schedule, "--run", run)
    _, second = _run(capsys, "assemble-day", schedule, "--run", run)

    assert second["data"]["version"] == 2
    assert (Path(run) / "plans" / "day-1-v1.json").is_file()
    assert (Path(run) / "plans" / "day-1-v2.json").is_file()


def test_assemble_day_fails_when_the_stops_and_the_schedule_disagree(capsys, tmp_path):
    """The one fault hand-assembly let through every later check."""
    run = _new_run(capsys, tmp_path)
    schedule = _write(tmp_path / "schedule.json", _day_schedule())
    stops = _write(
        tmp_path / "stops.json",
        {"stops": [{"kind": "rest", "name": "Rest stop", "duration_min": 20.0, "at_km": 20.0}]},
    )

    code, envelope = _run(capsys, "assemble-day", schedule, "--stops", stops, "--run", run)

    assert code == EXIT_CHECKS_FAILED
    assert "stop_time_disagrees_with_schedule" in _issue_codes(envelope)


def test_assemble_day_carries_the_judgement_from_its_own_file(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    schedule = _write(tmp_path / "schedule.json", _day_schedule())
    judgement = _write(
        tmp_path / "judgement.json",
        {
            "date": "2026-05-01",
            "uncertainties": ["No water was established after km 20."],
            "provisional": True,
        },
    )

    _, envelope = _run(capsys, "assemble-day", schedule, "--judgement", judgement, "--run", run)

    day = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
    assert day["date"] == "2026-05-01"
    assert day["provisional"] is True
    assert day["uncertainties"] == ["No water was established after km 20."]


def test_assemble_day_rejects_an_unknown_judgement_field(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    schedule = _write(tmp_path / "schedule.json", _day_schedule())
    judgement = _write(tmp_path / "judgement.json", {"provisonal": True})

    code, envelope = _run(capsys, "assemble-day", schedule, "--judgement", judgement, "--run", run)

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_plan"}


def test_assemble_day_refuses_a_day_with_no_span(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    payload = _day_schedule()
    del payload["data"]["span"]
    schedule = _write(tmp_path / "schedule.json", payload)

    code, envelope = _run(capsys, "assemble-day", schedule, "--run", run)

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_input"}


def test_save_plan_takes_its_days_from_assemble_day(capsys, tmp_path):
    """The day reaches the plan without passing through anyone's hands."""
    run = _new_run(capsys, tmp_path)
    schedule = _write(tmp_path / "schedule.json", _day_schedule())
    _, assembled = _run(capsys, "assemble-day", schedule, "--run", run)

    plan = json.loads(_sound_plan().model_dump_json())
    plan["days"] = []
    plan_path = _write(tmp_path / "plan.json", plan)

    code, envelope = _run(
        capsys, "save-plan", plan_path, "--day", assembled["data"]["path"], "--run", run
    )

    assert code == EXIT_OK
    assert envelope["data"]["days"] == 1
    saved = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
    assert saved["days"][0]["distance_km"] == 60.0


def test_save_plan_refuses_days_from_two_sources(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    schedule = _write(tmp_path / "schedule.json", _day_schedule())
    _, assembled = _run(capsys, "assemble-day", schedule, "--run", run)
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(_sound_plan().model_dump_json(indent=2), encoding="utf-8")

    code, envelope = _run(
        capsys, "save-plan", str(plan_path), "--day", assembled["data"]["path"], "--run", run
    )

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"plan_days_given_twice"}


def test_save_plan_writes_the_first_version(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(_sound_plan().model_dump_json(indent=2), encoding="utf-8")

    code, envelope = _run(capsys, "save-plan", str(plan_path), "--run", run)
    assert code == EXIT_OK
    assert envelope["data"]["version"] == 1
    assert envelope["data"]["previous_versions"] == []
    assert Path(envelope["data"]["path"]).is_file()
    assert Path(envelope["data"]["path"]).name == "plan-v1.json"


def test_save_plan_assigns_the_next_version_rather_than_overwriting(capsys, tmp_path):
    """A revision never replaces the plan it revises (R-06)."""
    run = _new_run(capsys, tmp_path)
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(_sound_plan().model_dump_json(indent=2), encoding="utf-8")

    _run(capsys, "save-plan", str(plan_path), "--run", run)
    _, second = _run(capsys, "save-plan", str(plan_path), "--run", run)

    assert second["data"]["version"] == 2
    assert second["data"]["previous_versions"] == [1]
    assert (Path(run) / "plans" / "plan-v1.json").is_file()
    assert (Path(run) / "plans" / "plan-v2.json").is_file()


def test_save_plan_says_when_it_assigned_a_different_version(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    plan = _sound_plan().model_copy(update={"version": 7})
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(plan.model_dump_json(indent=2), encoding="utf-8")

    _, envelope = _run(capsys, "save-plan", str(plan_path), "--run", run)
    assert envelope["status"] == "ok"
    issue = _issue(envelope, "plan_version_assigned")
    assert issue["detail"] == {"submitted": 7, "assigned": 1}
    assert envelope["data"]["version"] == 1


def test_save_plan_rejects_an_unknown_field(capsys, tmp_path):
    """The template is enforced where the plan is written, not only when checked."""
    run = _new_run(capsys, tmp_path)
    plan = json.loads(_sound_plan().model_dump_json())
    plan["max_distance_km"] = 90.0
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(json.dumps(plan), encoding="utf-8")

    code, envelope = _run(capsys, "save-plan", str(plan_path), "--run", run)
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_plan"}
    assert not (Path(run) / "plans").exists()


def test_save_plan_warns_about_a_plan_with_no_days(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    plan = _sound_plan().model_copy(update={"days": []})
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(plan.model_dump_json(indent=2), encoding="utf-8")

    code, envelope = _run(capsys, "save-plan", str(plan_path), "--run", run)
    assert code == EXIT_OK
    assert envelope["status"] == "warning"
    assert "plan_has_no_days" in _issue_codes(envelope)


def test_save_plan_stamps_the_time_it_was_saved(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(_sound_plan().model_dump_json(indent=2), encoding="utf-8")

    _, envelope = _run(capsys, "save-plan", str(plan_path), "--run", run)
    saved = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
    assert saved["created_at"] is not None
    assert saved["version"] == 1


def test_save_plan_records_the_call_in_the_run(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(_sound_plan().model_dump_json(indent=2), encoding="utf-8")

    _run(capsys, "save-plan", str(plan_path), "--run", run)
    events = (Path(run) / "events.jsonl").read_text(encoding="utf-8")
    assert "save-plan" in events


def test_save_plan_requires_a_run(capsys, tmp_path):
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(_sound_plan().model_dump_json(indent=2), encoding="utf-8")

    code, envelope = _run_exiting(capsys, "save-plan", str(plan_path))
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_arguments"}
    assert "--run" in envelope["message"]


def test_save_plan_rejects_a_directory_that_is_not_a_run(capsys, tmp_path):
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(_sound_plan().model_dump_json(indent=2), encoding="utf-8")

    code, envelope = _run(capsys, "save-plan", str(plan_path), "--run", str(tmp_path))
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"not_found"}


# --- save-worker-result ------------------------------------------------------


def _worker_result(**overrides) -> WorkerResult:
    defaults = {
        "worker": "research-places",
        "task": "Historic sites near the route",
        "candidates": [],
        "sources": [],
        "uncertainties": [],
        "failed_research": [],
        "budget_note": None,
    }
    return WorkerResult(**{**defaults, **overrides})


def _write_result(tmp_path, result: WorkerResult):
    path = tmp_path / "worker.json"
    path.write_text(result.model_dump_json(indent=2), encoding="utf-8")
    return path


def test_save_worker_result_writes_it_into_the_run(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    result = _worker_result(
        candidates=[Candidate(name="Castle", kind="attraction", at_km=20.0, source_ids=["s1"])],
        sources=[Source(id="s1", title="Municipal heritage register", tier="official")],
    )
    code, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )
    assert code == EXIT_OK
    assert envelope["data"]["candidates"] == 1
    assert envelope["data"]["sources"] == 1
    assert Path(envelope["data"]["path"]).is_file()
    assert Path(envelope["data"]["path"]).name == "research-places-1.json"


def test_save_worker_result_refuses_a_dangling_citation(capsys, tmp_path):
    """A citation pointing at nothing must not reach the run as evidence."""
    run = _new_run(capsys, tmp_path)
    result = _worker_result(
        candidates=[Candidate(name="Castle", kind="attraction", source_ids=["missing"])],
        sources=[Source(id="s1", title="x")],
    )
    code, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )
    assert code == EXIT_CHECKS_FAILED
    assert envelope["data"] is None
    assert _issue(envelope, "worker_source_ids_resolve")["severity"] == "error"
    assert not list((Path(run) / "workers").glob("*.json"))


def test_save_worker_result_warns_about_an_unsupported_candidate(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    result = _worker_result(candidates=[Candidate(name="Castle", kind="attraction")])
    code, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )
    assert code == EXIT_OK
    assert envelope["status"] == "warning"
    assert "worker_candidate_without_source" in _issue_codes(envelope)
    # Stored anyway: it is a record of what the worker said.
    assert Path(envelope["data"]["path"]).is_file()


def test_an_empty_result_is_saved_and_says_so(capsys, tmp_path):
    """Finding nothing is a legitimate outcome, and the run must record it."""
    run = _new_run(capsys, tmp_path)
    result = _worker_result(
        failed_research=["No candidate list was supplied, so nothing could be researched."],
        uncertainties=["Whether any historic site is near the route is unknown."],
        budget_note="None of the budget was spent.",
    )
    code, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )
    assert code == EXIT_OK
    assert envelope["status"] == "ok"
    found_nothing = _issue(envelope, "worker_found_nothing")
    assert found_nothing["severity"] == "info"
    assert "not evidence that nothing is there" in found_nothing["message"]
    assert envelope["data"]["failed_research"] == 1


def test_an_empty_result_that_explains_nothing_is_a_warning(capsys, tmp_path):
    """A silent empty result cannot be told from research that never ran."""
    run = _new_run(capsys, tmp_path)
    code, envelope = _run(
        capsys,
        "save-worker-result",
        str(_write_result(tmp_path, _worker_result())),
        "--run",
        run,
    )
    assert code == EXIT_OK
    assert envelope["status"] == "warning"
    assert "worker_silent_about_finding_nothing" in _issue_codes(envelope)


def test_save_worker_result_numbers_repeated_results(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    path = _write_result(tmp_path, _worker_result(failed_research=["nothing found"]))

    _run(capsys, "save-worker-result", str(path), "--run", run)
    _, second = _run(capsys, "save-worker-result", str(path), "--run", run)

    assert Path(second["data"]["path"]).name == "research-places-2.json"
    assert (Path(run) / "workers" / "research-places-1.json").is_file()


def test_save_worker_result_rejects_an_unknown_field(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    payload = json.loads(_worker_result(failed_research=["x"]).model_dump_json())
    payload["confidence"] = 0.9
    path = tmp_path / "worker.json"
    path.write_text(json.dumps(payload), encoding="utf-8")

    code, envelope = _run(capsys, "save-worker-result", str(path), "--run", run)
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_plan"}


def test_save_worker_result_records_the_call_in_the_run(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    path = _write_result(tmp_path, _worker_result(failed_research=["nothing found"]))
    _run(capsys, "save-worker-result", str(path), "--run", run)
    assert "save-worker-result" in (Path(run) / "events.jsonl").read_text(encoding="utf-8")


def test_save_worker_result_requires_a_run(capsys, tmp_path):
    path = _write_result(tmp_path, _worker_result(failed_research=["x"]))
    code, envelope = _run_exiting(capsys, "save-worker-result", str(path))
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_arguments"}


# --- match-stops -------------------------------------------------------------


def _searched_run(capsys, tmp_path, gpx, places: list[dict], radius: dict[str, float]) -> str:
    """A run holding a places artifact, without going near the network."""
    run = _new_run(capsys, tmp_path)
    directory = Path(run) / "places"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "places.json").write_text(
        json.dumps(
            {
                "length_km": 64.65,
                "categories": {name: {"radius_m": value} for name, value in radius.items()},
                "places": places,
            }
        ),
        encoding="utf-8",
    )
    (directory / "sources.json").write_text(
        json.dumps([{"id": f"osm-{name}-1"} for name in radius]), encoding="utf-8"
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


def _day_response(capsys, gpx, run: str, tmp_path) -> Path:
    _, envelope = _run(
        capsys, "evaluate-day", "--start-time", "08:00", "--gpx", str(gpx), "--run", run
    )
    path = tmp_path / "day.json"
    path.write_text(json.dumps(envelope), encoding="utf-8")
    return path


def _write_bins(path: Path) -> None:
    """A table with one dense kilometre, so the rule has a window to find."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "categories": {"attraction": {"radius_m": 2500.0}},
                "bins": [
                    {"from_km": 0.0, "to_km": 1.0, "counts": {"attraction": 8}},
                    {"from_km": 1.0, "to_km": 2.0, "counts": {"attraction": 1}},
                    {"from_km": 2.0, "to_km": 3.0, "counts": {"attraction": 1}},
                    {"from_km": 3.0, "to_km": 4.0, "counts": {"attraction": 1}},
                ],
            }
        ),
        encoding="utf-8",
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
    _write_bins(Path(run) / "places" / "route-bins-single-day.json")

    _, envelope = _run(capsys, "propose-areas", "--category", "attraction", "--run", run)

    area = envelope["data"]["areas"][0]
    # Named and documented: 1 + 0.5 + 0.25 each, so eight of them score 14.
    assert area["span"]["count"] == 8
    assert area["weight"] == pytest.approx(14.0)
    assert envelope["data"]["rule"]["candidate_weights"]["documented"] == pytest.approx(0.25)


def test_an_area_window_says_when_its_score_is_only_a_count(capsys, tmp_path, single_day_gpx):
    """An unweighted score is not presented as a weighted one."""
    run = _new_run(capsys, tmp_path)
    _write_bins(Path(run) / "places" / "route-bins-single-day.json")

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
    _, before = _run(capsys, "evaluate-day", "--start-time", "08:00", "--gpx", str(single_day_gpx))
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

    artifact = Path(run) / "plans" / "day-1-stops.json"
    assert artifact.exists()
    written = json.loads(artifact.read_text(encoding="utf-8"))
    assert written["stops"] == envelope["data"]["stops"]
    assert written["matching"]["reach_budget_m"] == pytest.approx(1000.0)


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


# --- propose-areas -----------------------------------------------------------


def _binned_run(capsys, tmp_path, counts: list[int], category: str = "attraction") -> str:
    """A run holding a route-bins artifact and the source that produced it."""
    run = _new_run(capsys, tmp_path)
    directory = Path(run) / "places"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "route-bins-test.json").write_text(
        json.dumps(
            {
                "bin_km": 1.0,
                "length_km": float(len(counts)),
                "categories": {category: {"radius_m": 2500.0, "status": "ok"}},
                "bins": [
                    {
                        "from_km": float(index),
                        "to_km": float(index + 1),
                        "counts": {category: count},
                    }
                    for index, count in enumerate(counts)
                ],
            }
        ),
        encoding="utf-8",
    )
    (directory / "sources.json").write_text(
        json.dumps([{"id": f"osm-{category}-1"}]), encoding="utf-8"
    )
    return run


def test_an_area_carries_its_measured_density_and_its_source(capsys, tmp_path):
    """The figures a rider weighs an hour against, in fields rather than prose."""
    run = _binned_run(capsys, tmp_path, [1] * 60 + [15, 178])

    code, envelope = _run(capsys, "propose-areas", "--run", run)

    assert code == EXIT_OK
    area = envelope["data"]["areas"][0]
    assert (area["span"]["from_km"], area["span"]["to_km"]) == (60.0, 62.0)
    assert area["span"]["count"] == 193
    assert area["span"]["per_km"] == pytest.approx(96.5)
    # Per square kilometre of the corridor searched: the span by twice the radius.
    assert area["span"]["per_km2"] == pytest.approx(19.3)
    assert area["span"]["source_ids"] == ["osm-attraction-1"]
    assert area["allowance_min"] == pytest.approx(60.0)
    assert "an estimate" in area["notes"].lower()


def test_the_occupancy_bound_comes_from_the_allowance(capsys, tmp_path):
    """Six candidates fill an hour at ten minutes a look; three do not.

    The bound is derived from the allowance rather than being a constant, which
    is what keeps a route with no cluster from promoting its own noise.
    """
    run = _binned_run(capsys, tmp_path, [1, 1, 1, 1, 5, 1, 1, 1])

    _, hour = _run(capsys, "propose-areas", "--run", run)
    _, half = _run(capsys, "propose-areas", "--run", run, "--allowance-min", "30")

    assert hour["data"]["rule"]["min_candidates"] == 6
    assert hour["data"]["areas"] == []
    assert half["data"]["rule"]["min_candidates"] == 3
    assert [area["span"]["count"] for area in half["data"]["areas"]] == [5]


def test_a_route_with_no_dense_stretch_says_so_rather_than_failing(capsys, tmp_path):
    run = _binned_run(capsys, tmp_path, [1, 2, 1, 2, 1, 2])

    code, envelope = _run(capsys, "propose-areas", "--run", run)

    assert code == EXIT_OK
    assert envelope["data"]["areas"] == []
    assert "not a gap" in envelope["message"]


def test_a_category_never_searched_is_unknown_rather_than_empty(capsys, tmp_path):
    """Absence of a count is not a count of zero (D-04)."""
    run = _binned_run(capsys, tmp_path, [1] * 60 + [15, 178])

    code, envelope = _run(capsys, "propose-areas", "--run", run, "--category", "rest")

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"category_not_searched"}
    assert _issue(envelope, "category_not_searched")["detail"]["searched"] == ["attraction"]


def test_proposing_areas_without_a_bins_artifact_is_refused(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)

    code, envelope = _run(capsys, "propose-areas", "--run", run)

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"route_bins_missing"}


def test_the_areas_are_written_into_the_run(capsys, tmp_path):
    run = _binned_run(capsys, tmp_path, [1] * 60 + [15, 178])

    _, envelope = _run(capsys, "propose-areas", "--run", run)

    artifact = Path(run) / "plans" / "areas-attraction.json"
    assert artifact.exists()
    written = json.loads(artifact.read_text(encoding="utf-8"))
    assert written["areas"] == envelope["data"]["areas"]
    assert written["rule"]["core_factor"] == pytest.approx(2.0)


def test_a_run_records_the_commit_it_was_planned_from(capsys, tmp_path, monkeypatch):
    monkeypatch.setattr(
        "gpx_to_trip.cli._source_provenance",
        lambda: ("3db6a38f0000000000000000000000000000000f", False),
    )
    _, envelope = _run(capsys, "new-run", "--slug", "test", "--runs-dir", str(tmp_path))
    manifest = json.loads(Path(envelope["data"]["manifest"]).read_text(encoding="utf-8"))
    assert manifest["source_commit"] == "3db6a38f0000000000000000000000000000000f"
    assert manifest["source_dirty"] is False


def test_provenance_is_unknown_when_git_cannot_be_asked(monkeypatch):
    """No git, no repository, no provenance -- and no failed call either."""

    def no_git(*args, **kwargs):
        raise FileNotFoundError("git")

    monkeypatch.setattr("gpx_to_trip.cli.subprocess.run", no_git)
    assert _source_provenance() == (None, None)


def test_provenance_is_unknown_outside_this_packages_repository(monkeypatch):
    """A caller standing in an unrelated repository must not lend it its commit."""
    monkeypatch.setattr("gpx_to_trip.cli._git_output", lambda package_dir, *a: "/elsewhere\n")
    assert _source_provenance() == (None, None)
