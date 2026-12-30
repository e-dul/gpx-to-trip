"""The request's step called with values, no command line: its checks, its write, its row."""

from __future__ import annotations

from gpx_to_trip.runs import create_run
from gpx_to_trip.steps.request import CheckedRequest, checked_request, save_request
from gpx_to_trip.types.result import EXIT_CHECKS_FAILED, EXIT_OK

RECORD = {
    "request": {
        "title": "Bardo to Swidnica",
        "track": "example/single-day.gpx",
        "default_start_time": "08:00",
        "mandatory_stops": ["Zamek Grodno"],
    },
    "stated": {"default_start_time": "eight in the morning"},
    "quotes": {"mandatory_stops": {"Zamek Grodno": ["I want to see Zamek Grodno"]}},
    "source": "conversation with the rider",
}


def test_a_request_is_saved_and_its_row_names_the_draft(tmp_path):
    run = create_run("steps", runs_dir=tmp_path)

    result = save_request(run, RECORD, draft="drafts/record.json")

    assert result.exit_code == EXIT_OK
    row = run.latest_document("request-record")
    assert (row["path"], row["parameters"]) == (
        "input/request-record-v1.json",
        {"record": "drafts/record.json"},
    )
    assert result.data["path"] == str(run.path / row["path"])


def test_an_amendment_records_that_it_is_one_and_the_version_it_amends(tmp_path):
    run = create_run("steps", runs_dir=tmp_path)
    save_request(run, RECORD, draft="record.json")
    amendment = {
        "request": {"default_start_time": "09:00"},
        "stated": {"default_start_time": "make it nine"},
    }

    result = save_request(run, amendment, draft="amendment.json", amend=True)

    assert result.exit_code == EXIT_OK, result.to_dict()
    row = run.latest_document("request-record")
    assert row["parameters"] == {"record": "amendment.json", "amend": True}
    assert row["derived_from"] == ["input/request-record-v1.json"]
    assert result.data["request"]["default_start_time"].startswith("09:00")


def test_a_draft_is_checked_without_being_written(tmp_path):
    run = create_run("steps", runs_dir=tmp_path)

    sound = checked_request(run, RECORD, draft="record.json", amend=False)
    refused = checked_request(
        run, {**RECORD, "stated": {}, "quotes": {}}, draft="record.json", amend=False
    )

    assert isinstance(sound, CheckedRequest)
    assert sound.record.request.mandatory_stops == ["Zamek Grodno"]
    assert refused.exit_code == EXIT_CHECKS_FAILED and refused.data is None
    assert run.documents() == []


def test_an_assumption_over_the_riders_value_is_refused_and_nothing_is_written(tmp_path):
    run = create_run("steps", runs_dir=tmp_path)
    save_request(run, RECORD, draft="record.json")
    amendment = {
        "request": {"default_start_time": "09:00"},
        "assumed": {"default_start_time": "a usual start"},
    }

    result = save_request(run, amendment, draft="amendment.json", amend=True)

    assert result.exit_code == EXIT_CHECKS_FAILED
    assert "request_assumption_over_rider" in [issue.code for issue in result.issues]
    assert run.latest_document("request-record")["path"] == "input/request-record-v1.json"
