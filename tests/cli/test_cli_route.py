"""Tests for the schema and inspect-route subcommands."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from helpers.cli_helpers import MINIMAL_GPX, _issue, _issue_codes, _new_run, _run, _run_exiting

from gpx_to_trip.constants.route import SUMMARY_PROFILE_BINS
from gpx_to_trip.models import (
    MODELS,
)
from gpx_to_trip.runs import open_run
from gpx_to_trip.types.result import EXIT_CHECKS_FAILED, EXIT_INPUT_ERROR, EXIT_OK

# --- schema ------------------------------------------------------------------


def test_schema_describes_the_request_model(capsys):
    code, envelope = _run(capsys, "schema", "--model", "trip-request")
    assert code == EXIT_OK
    assert envelope["status"] == "ok"
    assert list(envelope["data"]["models"]) == ["trip-request"]
    described = envelope["data"]["models"]["trip-request"]
    assert described["class"] == "TripRequest"
    schema = described["schema"]
    assert set(schema["required"]) == {"title", "track", "default_start_time"}
    assert schema["additionalProperties"] is False
    assert "title" in envelope["message"]


def test_schema_covers_models_beyond_the_request(capsys):
    code, envelope = _run(capsys, "schema", "--model", "worker-result")
    assert code == EXIT_OK
    assert envelope["data"]["models"]["worker-result"]["class"] == "WorkerResult"


def test_schema_serves_every_registered_model(capsys):
    for name in MODELS:
        code, envelope = _run(capsys, "schema", "--model", name)
        assert code == EXIT_OK, name
        assert envelope["data"]["models"][name]["schema"]["properties"], name


def test_schema_rejects_an_unknown_model(capsys):
    code, envelope = _run_exiting(capsys, "schema", "--model", "nonsense")
    assert code == EXIT_INPUT_ERROR
    assert envelope["status"] == "error"
    assert _issue_codes(envelope) == {"invalid_arguments"}
    assert "trip-request" in envelope["message"]


def test_schema_example_is_a_document_the_saving_command_accepts(capsys):
    """Built from the models, an example validates; the request's passes save-request's review."""
    from gpx_to_trip.cli.route import EXAMPLES
    from gpx_to_trip.constants.runs import PLAN_TOOL_FIELDS
    from gpx_to_trip.models.request_record import RequestAmendment, RequestRecord
    from gpx_to_trip.request.draft import example_record
    from gpx_to_trip.request.review import review_request
    from gpx_to_trip.request.versions import amend_record

    for name in EXAMPLES:
        code, envelope = _run(capsys, "schema", "--model", name, "--example")
        assert code == EXIT_OK, name
        row = envelope["data"]["models"][name]
        assert "schema" not in row, name
        example = row["example"]
        if name == "plan":
            # The draft carries none of the fields save-plan fills from the run.
            assert not PLAN_TOOL_FIELDS & set(example)
            example = {**example, "request": example_record()["request"]}
        MODELS[name].model_validate(example)

    # The amendment applies to the request record's example by --amend's rules.
    _, envelope = _run(capsys, "schema", "--model", "request-amendment", "--example")
    amended, issues = amend_record(
        RequestRecord.model_validate(example_record()),
        RequestAmendment.model_validate(envelope["data"]["models"]["request-amendment"]["example"]),
    )
    assert amended is not None, issues

    _, envelope = _run(capsys, "schema", "--model", "request-record", "--example")
    review = review_request(
        RequestRecord.model_validate(envelope["data"]["models"]["request-record"]["example"])
    )
    assert not [issue for issue in review.issues if issue.severity == "error"]
    # The three accounts side by side are what the example is for, and the
    # fields drafts got wrong without it: a list beside a string (X-22).
    example = envelope["data"]["models"]["request-record"]["example"]
    assert example["stated"] and example["assumed"] and example["derived"]
    assert isinstance(example["request"]["preferences"]["stop_preferences"], list)
    assert isinstance(example["request"]["notes"], str)
    assert example["request"]["rider"] and example["request"]["day_terms"]
    # A rhythm the rider states: a smoke run read the schema for it.
    assert example["request"]["preferences"]["break_every"]["every"]["km"] == 25


def test_schema_example_of_a_model_without_one_is_refused(capsys):
    code, envelope = _run(capsys, "schema", "--model", "stop-candidates", "--example")
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"no_example"}
    assert "request-record" in envelope["message"]


@pytest.mark.parametrize("options", [[], ["--example"]])
def test_schema_of_several_models_is_each_ones_answer_in_the_order_asked(capsys, options):
    """D-92: one shape for one model or several, so one path reads both."""
    names = ["stop-readings", "request-record", "stop-readings"]
    asked = [part for name in names for part in ("--model", name)]
    _, together = _run(capsys, "schema", *asked, *options)

    apart = [_run(capsys, "schema", "--model", name, *options)[1] for name in names[:2]]
    models = together["data"]["models"]
    assert list(models) == names[:2]
    assert models == {**apart[0]["data"]["models"], **apart[1]["data"]["models"]}
    assert all(row["class"] in together["message"] for row in models.values())


def test_schema_examples_with_a_model_that_has_none_name_it(capsys):
    argv = ["--model", "plan", "--model", "stop-candidates", "--example"]
    code, envelope = _run(capsys, "schema", *argv)
    assert code == EXIT_INPUT_ERROR and _issue_codes(envelope) == {"no_example"}
    assert "No example of stop-candidates;" in envelope["message"]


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


def test_missing_elevation_is_reported_as_considered_flat(capsys, tmp_path):
    gpx = tmp_path / "flat.gpx"
    points = "".join(f'<trkpt lat="{50 + i / 100:.4f}" lon="16.0"></trkpt>' for i in range(20))
    gpx.write_text(
        '<?xml version="1.0"?>'
        '<gpx version="1.1" creator="test" xmlns="http://www.topografix.com/GPX/1/1">'
        f"<trk><name>No elevation</name><trkseg>{points}</trkseg></trk></gpx>",
        encoding="utf-8",
    )
    _, envelope = _run(capsys, "inspect-route", str(gpx))
    assert envelope["status"] == "warning"
    assert "no_elevation" in _issue_codes(envelope)
    assert "no elevation data, considered flat" in envelope["message"]


# --- inspect-route elevation profile -----------------------------------------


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
    _, closed = _run(capsys, "close-run", "--run", run, "--status", "abandoned")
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


def test_a_profile_that_cannot_be_written_is_a_warning_beside_the_summary(
    capsys, tmp_path, multi_day_gpx
):
    blocker = tmp_path / "a-file"
    blocker.write_text("")
    target = blocker / "profile.json"

    code, envelope = _run(capsys, "inspect-route", str(multi_day_gpx), "--profile-out", str(target))

    assert code == EXIT_OK
    issue = _issue(envelope, "profile_detail_unwritable")
    assert issue["severity"] == "warning"
    assert issue["detail"] == {"target": str(target)}
    assert envelope["data"]["profile"]["detail"] is None
    assert envelope["data"]["distance_km"] > 0


def test_bin_km_changes_the_saved_resolution(capsys, tmp_path, multi_day_gpx):
    fine = tmp_path / "fine.json"
    coarse = tmp_path / "coarse.json"
    _run(capsys, "inspect-route", str(multi_day_gpx), "--profile-out", str(fine), "--bin-km", "1")
    _run(
        capsys, "inspect-route", str(multi_day_gpx), "--profile-out", str(coarse), "--bin-km", "10"
    )

    assert len(json.loads(fine.read_text())["bins"]) > len(json.loads(coarse.read_text())["bins"])


def test_a_flat_profile_without_elevation(capsys, tmp_path):
    gpx = tmp_path / "flat.gpx"
    points = "".join(f'<trkpt lat="{50 + i / 100:.4f}" lon="16.0"></trkpt>' for i in range(20))
    gpx.write_text(
        '<?xml version="1.0"?>'
        '<gpx version="1.1" creator="test" xmlns="http://www.topografix.com/GPX/1/1">'
        f"<trk><name>No elevation</name><trkseg>{points}</trkseg></trk></gpx>",
        encoding="utf-8",
    )
    _, envelope = _run(capsys, "inspect-route", str(gpx))

    assert envelope["data"]["profile"]["ascent_m"] == 0.0
    assert envelope["data"]["profile"]["elevation_coverage"] == 0.0
    assert envelope["data"]["ascent_m"] == 0.0


def test_inspect_route_lists_the_climbs_by_score(capsys, single_day_gpx):
    """single-day.gpx: the long climb from km 2.4 first, then the steep one from 18.5 (D-110)."""
    from helpers.cli_helpers import _run

    _, envelope = _run(capsys, "inspect-route", str(single_day_gpx), "--climbs", "--top", "2")

    climbs = envelope["data"]["climbs"]
    assert climbs["found"] == 6 and climbs["order"] == "score"
    assert [
        (c["start_km"], c["end_km"], c["average_grade_pct"], c["steepest_grade_pct"])
        for c in climbs["listed"]
    ] == [(2.4, 11.85, 3.5, 9.0), (18.46, 20.05, 7.0, 10.1)]
    assert "6 climbs, the first 2 by score listed" in envelope["message"]


def test_inspect_route_lists_a_days_climbs(capsys, example_dir):
    """The 12-21 run's day 2, km 68 to 128 of multi-day-alt.gpx: its climbs are the route's."""
    from helpers.cli_helpers import _run

    gpx = str(example_dir / "multi-day-alt.gpx")
    _, day = _run(capsys, "inspect-route", gpx, "--climbs", "--from-km", "68", "--to-km", "128")
    _, route = _run(capsys, "inspect-route", gpx, "--climbs", "--order", "route", "--top", "99")

    listed = day["data"]["climbs"]["listed"]
    assert [(c["start_km"], c["gain_m"]) for c in listed[:3]] == [
        (70.1, 83.8),
        (101.34, 63.4),
        (114.67, 67.8),
    ]
    inside = {c["start_km"] for c in route["data"]["climbs"]["listed"] if 68 <= c["start_km"] < 128}
    assert {c["start_km"] for c in listed} <= inside
    assert "between km 68 and km 128" in day["message"]


def test_inspect_route_refuses_a_span_ending_before_it_starts(capsys, single_day_gpx):
    from helpers.cli_helpers import _run

    _, envelope = _run(
        capsys, "inspect-route", str(single_day_gpx), "--climbs", "--from-km", "10", "--to-km", "5"
    )
    assert envelope["status"] == "error"
    assert envelope["issues"][0]["code"] == "bad_span"


def test_schema_given_a_run_is_recorded_in_it_and_answers_the_same(capsys, tmp_path):
    run = open_run(_new_run(capsys, tmp_path))
    argv = ("schema", "--example", "--model", "plan", "--model", "stop-fit")

    _, alone = _run(capsys, *argv)
    code, recorded = _run(capsys, *argv, "--run", str(run.path))

    assert code == EXIT_OK and recorded["data"] == alone["data"]
    (call,) = [e for e in run.events() if e.get("command") == "schema"]
    assert call["status"] == "ok" and call["args"]["model"] == ["plan", "stop-fit"]
