"""Tests for query-local-facts (D-101). Offline; a fixture store stands in for the package's."""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import pytest
from helpers.cli_helpers import _issue_codes, _new_run, _run

from gpx_to_trip import local_facts
from gpx_to_trip.models.country_facts import CountryFacts
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.request_record import RequestRecord
from gpx_to_trip.runs import open_run
from gpx_to_trip.types.result import EXIT_INPUT_ERROR, EXIT_OK

_SOURCE = {
    "url": "https://example.gov.pl/sundays",
    "title": "Trading Sundays 2026",
    "retrieved": "2026-11-20",
    "extracted_from": "page",
}
_PL = {
    "country": "PL",
    "rules": {
        "trading_ban": {
            "covers": ["shop=supermarket"],
            "days": ["sunday", "public_holiday"],
            "source": _SOURCE,
        }
    },
    "years": {
        "2026": {
            "trading_sundays": {
                "dates": [{"date": "2026-12-13", "source": _SOURCE}],
                "complete": True,
                "complete_source": _SOURCE,
            }
        }
    },
}


@pytest.fixture
def store(monkeypatch):
    held = {"PL": CountryFacts.model_validate(_PL)}
    monkeypatch.setattr(local_facts, "load", lambda country: held.get(country))
    monkeypatch.setattr("gpx_to_trip.cli.local_facts.load", lambda country: held.get(country))
    return held


def test_a_country_s_file_reads_whole_and_narrows_by_field(capsys, store):
    code, envelope = _run(capsys, "query-local-facts", "PL")
    assert code == EXIT_OK, envelope
    assert envelope["data"]["held"] is True
    assert envelope["data"]["rules"]["trading_ban"]["covers"] == ["shop=supermarket"]

    code, narrowed = _run(capsys, "query-local-facts", "PL", "--field", "years.2026")
    assert code == EXIT_OK, narrowed
    assert narrowed["data"] == {"years.2026": envelope["data"]["years"]["2026"]}


def test_a_date_reads_its_status_with_the_facts_it_rests_on(capsys, store):
    code, envelope = _run(capsys, "query-local-facts", "PL", "--date", "2026-11-22")

    assert code == EXIT_OK, envelope
    data = envelope["data"]
    # A non-trading Sunday: the 2026 list is the whole year's.
    assert data["status"] == "ban"
    assert {fact["url"] for fact in data["facts"]} == {_SOURCE["url"]}


def test_a_date_the_store_cannot_place_reads_unknown_and_why(capsys, store):
    code, envelope = _run(capsys, "query-local-facts", "PL", "--date", "2026-11-25")

    assert code == EXIT_OK, envelope
    assert envelope["data"]["status"] == "unknown"
    assert "public holidays" in envelope["data"]["unknown_why"]


def test_a_country_with_no_file_says_so(capsys, store):
    code, envelope = _run(capsys, "query-local-facts", "CZ")

    assert code == EXIT_OK, envelope
    assert envelope["data"]["held"] is False
    assert _issue_codes(envelope) == {"local_facts_none"}


def test_a_run_reads_each_day_and_stretch_of_its_request(capsys, tmp_path, store):
    run = _new_run(capsys, tmp_path)
    trip = TripRequest(
        title="t",
        track="t.gpx",
        default_start_time="09:00",
        start_date=dt.date(2026, 12, 13),
        days=1,
        stretches=[{"country": "PL", "time_zone": "Europe/Warsaw"}],
    )
    open_run(run).write_revision(
        "request-record",
        RequestRecord(request=trip, source="test").model_dump(mode="json"),
        directory="input",
    )

    code, envelope = _run(capsys, "query-local-facts", "--run", run)

    assert code == EXIT_OK, envelope
    (day,) = envelope["data"]["days"]
    assert (day["day"], day["country"], day["status"]) == (1, "PL", "unknown")
    assert _issue_codes(envelope) == {"ride_date_status_unknown"}


def test_neither_a_country_nor_a_run_is_refused(capsys):
    code, envelope = _run(capsys, "query-local-facts")

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"country_or_run_needed"}


def _draft(tmp_path, holidays: list[str], complete: bool = False) -> str:
    page = {**_SOURCE, "quote": "the page says so"}
    raw = {
        "country": "PL",
        "years": {
            "2026": {
                "public_holidays": {
                    "dates": [{"date": d, "source": page} for d in holidays],
                    "complete": complete,
                    **({"complete_source": page} if complete else {}),
                }
            }
        },
    }
    path = tmp_path / "draft.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    return str(path)


@pytest.fixture
def writable_store(monkeypatch, tmp_path, store):
    """The checkout's store file, in a temporary folder."""
    target = tmp_path / "store" / "PL.json"
    monkeypatch.setattr("gpx_to_trip.local_facts_store.store_file", lambda country: target)
    monkeypatch.setattr("gpx_to_trip.cli.local_facts.store_file", lambda country: target)
    return target


def test_save_writes_a_labelled_proposal_and_leaves_the_store_alone(capsys, tmp_path, store):
    proposals = tmp_path / "proposals"

    code, envelope = _run(
        capsys,
        "save-local-facts",
        _draft(tmp_path, ["2026-11-11"]),
        "--proposals-dir",
        str(proposals),
    )

    assert code == EXIT_OK, envelope
    assert envelope["data"]["counts"] == {"new": 1, "held": 0, "conflict": 0}
    assert envelope["data"]["path"] == str(proposals / "PL-001.json")
    written = json.loads((proposals / "PL-001.json").read_text(encoding="utf-8"))
    assert written["labels"][0]["status"] == "new"
    assert "2026" not in store["PL"].years or store["PL"].years["2026"].public_holidays is None


def test_save_refuses_a_fact_without_the_pages_words(capsys, tmp_path, store):
    path = tmp_path / "draft.json"
    raw = json.loads(Path(_draft(tmp_path, ["2026-11-11"])).read_text(encoding="utf-8"))
    raw["years"]["2026"]["public_holidays"]["dates"][0]["source"].pop("quote")
    path.write_text(json.dumps(raw), encoding="utf-8")

    code, envelope = _run(
        capsys, "save-local-facts", str(path), "--proposals-dir", str(tmp_path / "p")
    )

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"local_fact_unquoted"}
    assert not (tmp_path / "p").exists()


def test_merge_adds_a_reviewed_proposals_new_facts(capsys, tmp_path, writable_store):
    _, saved = _run(
        capsys,
        "save-local-facts",
        _draft(tmp_path, ["2026-11-11"]),
        "--proposals-dir",
        str(tmp_path / "p"),
    )

    code, envelope = _run(capsys, "merge-local-facts", saved["data"]["path"])

    assert code == EXIT_OK, envelope
    merged = CountryFacts.model_validate_json(writable_store.read_text(encoding="utf-8"))
    assert [d.date.isoformat() for d in merged.years["2026"].public_holidays.dates] == [
        "2026-11-11"
    ]
    # The fixture store's trading Sundays are kept beside it.
    assert merged.years["2026"].trading_sundays.complete


def test_merge_refuses_a_conflict_and_writes_nothing(capsys, tmp_path, writable_store):
    """The fixture store's 2026 trading Sundays are the whole year's: 20 Dec is not one."""
    page = {**_SOURCE, "quote": "the page says so"}
    raw = {
        "country": "PL",
        "years": {
            "2026": {
                "trading_sundays": {
                    "dates": [{"date": "2026-12-20", "source": page}],
                    "complete": False,
                }
            }
        },
    }
    draft = tmp_path / "draft.json"
    draft.write_text(json.dumps(raw), encoding="utf-8")
    _, saved = _run(capsys, "save-local-facts", str(draft), "--proposals-dir", str(tmp_path / "p"))
    assert "local_fact_conflict" in _issue_codes(saved)

    code, envelope = _run(capsys, "merge-local-facts", saved["data"]["path"])

    assert code != EXIT_OK
    assert "local_facts_conflict" in _issue_codes(envelope)
    assert not writable_store.exists()
