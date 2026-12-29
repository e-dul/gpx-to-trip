"""Tests for the intake: a worker's file read leniently and repaired from the run (D-96)."""

from __future__ import annotations

import datetime as dt
import json

import pytest
from pydantic import ValidationError

from gpx_to_trip.models.research import BriefCandidate, WorkerBrief
from gpx_to_trip.models.sources import Source
from gpx_to_trip.types.places import Place
from gpx_to_trip.worker.intake import IntakeRefusal, read_worker_result

RIDE = dt.date(2026, 6, 6)


def _brief(*candidates: BriefCandidate) -> WorkerBrief:
    return WorkerBrief(
        research_plan="workers/research-plan-001.json",
        research_plan_version=1,
        worker="research-sights",
        topic="sights",
        depth="deep",
        ride_date=RIDE,
        from_km=0.0,
        to_km=60.0,
        retrieval_quota=4,
        candidate_floor=1,
        example="workers/contract/worker-result.example.json",
        contract="workers/contract/worker-result.schema.json",
        output_path="workers/inbox/research-sights-plan-1.json",
        prefetch="used",
        candidates=list(candidates),
    )


def _briefed(ref: str = "way/11", claims=("identity", "access", "hours")) -> BriefCandidate:
    return BriefCandidate(ref=ref, name="Zamek", at_km=12.0, claims=list(claims))


def _official(id_: str = "s1", applies_to: str | None = None) -> dict:
    return {
        "id": id_,
        "title": "Operator",
        "tier": "official",
        "applies_to": applies_to,
        "retrieved_at": "2026-06-01T08:00:00Z",
        "candidate_refs": ["way/11"],
    }


def _read(payload: dict | str, brief: WorkerBrief | None = None, references=None, recorded=None):
    text = payload if isinstance(payload, str) else json.dumps(payload)
    return read_worker_result(
        text,
        brief=brief if brief is not None else _brief(_briefed()),
        references=references or {},
        recorded=recorded or {},
    )


def _codes(intake) -> set[str]:
    return {issue.code for issue in intake.issues}


def _candidate(**fields) -> dict:
    return {"osm_type": "way", "osm_id": 11, **fields}


def test_a_candidate_written_without_a_name_is_named_from_the_brief():
    """The smoke run of 2026-11-30: every candidate without name, refused twice."""
    intake = _read({"worker": "research-sights", "task": "t", "candidates": [_candidate()]})

    candidate = intake.result.candidates[0]
    assert (candidate.name, candidate.at_km, candidate.name_as_returned) == ("Zamek", 12.0, None)
    assert _codes(intake) >= {"worker_name_from_discovery", "worker_position_from_discovery"}


def test_a_worker_s_own_spelling_is_kept_beside_discovery_s_name():
    intake = _read(
        {
            "worker": "research-sights",
            "task": "t",
            "candidates": [_candidate(name="Zamek (Krzyżowa)", at_km=12.0)],
        }
    )

    candidate = intake.result.candidates[0]
    assert (candidate.name, candidate.name_as_returned) == ("Zamek", "Zamek (Krzyżowa)")
    assert "worker_position_from_discovery" not in _codes(intake)


def test_a_candidate_outside_the_brief_is_named_from_discovery():
    place = Place("node", 22, "food", "Sklep", 50.0, 16.0, 30.0, 40.0, {})

    intake = _read(
        {
            "worker": "research-sights",
            "task": "t",
            "candidates": [{"osm_type": "node", "osm_id": 22}],
        },
        references={("node", 22): [place]},
    )

    assert (intake.result.candidates[0].name, intake.result.candidates[0].at_km) == ("Sklep", 30.0)


def test_a_worker_s_own_find_keeps_the_name_it_wrote():
    intake = _read({"worker": "research-sights", "task": "t", "candidates": [{"name": "A chapel"}]})

    assert intake.result.candidates[0].name == "A chapel"
    assert "worker_name_from_discovery" not in _codes(intake)


def test_a_tier_spelled_with_a_hyphen_is_read():
    """Run 20261207T162340Z: `crowd-sourced` refused the services result."""
    source = {**_official(), "tier": "crowd-sourced"}
    intake = _read({"worker": "research-sights", "task": "t", "sources": [source]})

    assert intake.result.sources[0].tier == "crowd_sourced"


def test_a_kind_outside_the_list_is_saved_as_other():
    """Three recorded refusals: shop, restaurant, shop."""
    intake = _read(
        {
            "worker": "research-sights",
            "task": "t",
            "candidates": [_candidate(name="Zamek", at_km=12.0, kind="shop")],
        }
    )

    assert intake.result.candidates[0].kind == "other"
    issue = next(i for i in intake.issues if i.code == "worker_kind_outside_list")
    assert issue.severity == "info"
    assert issue.detail["repairs"][0]["was"] == "shop"


def test_a_reference_written_as_one_string_is_split():
    intake = _read({"worker": "research-sights", "task": "t", "candidates": [{"ref": "way/11"}]})

    assert intake.result.candidates[0].ref() == "way/11"
    assert "worker_reference_form_repaired" in _codes(intake)


def test_a_reference_type_in_another_case_is_lowered_and_said():
    intake = _read(
        {
            "worker": "research-sights",
            "task": "t",
            "candidates": [{"osm_type": "Way", "osm_id": 11}],
        }
    )

    assert intake.result.candidates[0].ref() == "way/11"
    assert intake.result.repairs[0].field == "osm_type"


def test_a_control_character_inside_a_string_is_read_leniently():
    """A recorded refusal: a tab typed raw inside a note."""
    text = (
        '{"worker": "research-sights", "task": "t", "candidates": '
        '[{"osm_type": "way", "osm_id": 11, "notes": "open\tdaily"}]}'
    )

    intake = _read(text)

    assert intake.result.candidates[0].notes == "open\tdaily"
    assert "worker_result_control_character" in _codes(intake)


def test_a_file_that_is_not_json_is_refused():
    with pytest.raises(IntakeRefusal):
        _read('{"worker": "research-sights", ')


def test_a_field_outside_the_model_is_still_refused():
    with pytest.raises(ValidationError):
        _read({"worker": "research-sights", "task": "t", "confidence": 0.9})


def test_a_line_break_in_a_claims_value_is_refused_naming_the_claim():
    """Not folded: a value's shape is not the tool's to repair (D-96), the coordinator's is."""
    hours = {"status": "lead", "source_ids": ["s"], "value": "Mon-Fri 9-17\nSat 10-14"}
    with pytest.raises(ValidationError, match=r"claims\.hours\.value[\s\S]*single line"):
        _read(
            {
                "worker": "research-sights",
                "task": "t",
                "candidates": [_candidate(claims={"hours": hours})],
                "sources": [{"id": "s", "title": "The museum", "tier": "official"}],
            },
            brief=_brief(_briefed(claims=["hours"])),
        )


def test_a_confirmed_on_a_blog_is_saved_as_a_lead():
    intake = _read(
        {
            "worker": "research-sights",
            "task": "t",
            "candidates": [
                _candidate(
                    claims={"hours": {"status": "confirmed", "source_ids": ["b"], "value": "9-17"}}
                )
            ],
            "sources": [{"id": "b", "title": "A blog", "tier": "editorial"}],
        },
        brief=_brief(_briefed(claims=["hours"])),
    )

    assert intake.result.candidates[0].claims["hours"].status == "lead"
    issue = next(i for i in intake.issues if i.code == "worker_claim_below_bar")
    assert issue.severity == "warning"


@pytest.mark.parametrize(
    ("applies_to", "status"),
    [
        ("2026-11-01 to 2027-03-31", "lead"),  # winter hours, a June ride
        ("2026-04-01 to 2026-10-31", "confirmed"),
        (None, "confirmed"),  # no period stated: untestable, not a lead (D-29)
    ],
)
def test_a_period_that_excludes_the_ride_date_makes_a_lead(applies_to, status):
    intake = _read(
        {
            "worker": "research-sights",
            "task": "t",
            "candidates": [
                _candidate(
                    claims={"hours": {"status": "confirmed", "source_ids": ["s1"], "value": "9-17"}}
                )
            ],
            "sources": [_official(applies_to=applies_to)],
        },
        brief=_brief(_briefed(claims=["hours"])),
    )

    assert intake.result.candidates[0].claims["hours"].status == status
    assert ("worker_claim_outside_ride_date" in _codes(intake)) == (status == "lead")


def test_a_claim_the_result_cites_from_the_run_is_read_at_the_run_s_tier():
    recorded = {"prefetch-1-1": Source(id="prefetch-1-1", title="Wiki", tier="crowd_sourced")}

    intake = _read(
        {
            "worker": "research-sights",
            "task": "t",
            "candidates": [
                _candidate(
                    claims={
                        "identity": {
                            "status": "confirmed",
                            "source_ids": ["prefetch-1-1"],
                            "value": "a castle",
                        }
                    }
                )
            ],
        },
        brief=_brief(_briefed(claims=["identity"])),
        recorded=recorded,
    )

    assert intake.result.candidates[0].claims["identity"].status == "confirmed"


def test_an_unwritten_claim_is_never_reached_not_not_found():
    intake = _read(
        {
            "worker": "research-sights",
            "task": "t",
            "candidates": [
                _candidate(
                    claims={"identity": {"status": "confirmed", "source_ids": ["s1"], "value": "x"}}
                )
            ],
            "sources": [_official()],
        }
    )

    candidate = intake.result.candidates[0]
    assert set(candidate.claims) == {"identity"}
    assert [(e.claim, e.reason) for e in intake.result.not_researched] == [
        ("access", "quota_spent"),
        ("hours", "quota_spent"),
    ]
    assert "worker_claim_never_reached" in _codes(intake)


def test_after_an_identity_not_found_the_rest_is_nothing_searchable():
    intake = _read(
        {
            "worker": "research-sights",
            "task": "t",
            "candidates": [_candidate(claims={"identity": {"status": "not_found"}})],
        }
    )

    assert {e.reason for e in intake.result.not_researched} == {"nothing_searchable"}


def test_after_a_closed_access_the_rest_does_not_apply():
    intake = _read(
        {
            "worker": "research-sights",
            "task": "t",
            "candidates": [
                _candidate(
                    claims={
                        "identity": {"status": "confirmed", "source_ids": ["s1"], "value": "x"},
                        "access": {"status": "contradicted", "source_ids": ["s1"]},
                    }
                )
            ],
            "sources": [_official()],
        }
    )

    hours = intake.result.candidates[0].claims["hours"]
    assert (hours.status, hours.source_ids) == ("not_applicable", ["s1"])
    assert intake.result.not_researched == []
    repair = next(r for r in intake.result.repairs if r.field == "claims.hours")
    assert (repair.code, repair.now) == ("worker_claim_after_closed_access", "not_applicable")
    assert "worker_claim_after_closed_access" in _codes(intake)


def test_every_repair_is_listed_in_the_saved_result():
    intake = _read(
        {
            "worker": "research-sights",
            "task": "t",
            "candidates": [_candidate(kind="restaurant")],
        }
    )

    assert {r.code for r in intake.result.repairs} == _codes(intake)


def _dated(*written: str) -> str:
    return json.dumps(
        {
            "worker": "research-sights",
            "task": "t",
            "candidates": [],
            "sources": [{**_official(f"s{i}"), "retrieved_at": w} for i, w in enumerate(written)],
        }
    )


SAVED = dt.datetime(2026, 6, 2, 9, 30, tzinfo=dt.UTC)


def _stamped(*written: str, created: dt.datetime | None = None):
    brief = _brief(_briefed()).model_copy(update={"created_at": created})
    return read_worker_result(
        _dated(*written), brief=brief, references={}, recorded={}, saved_at=SAVED
    )


def test_a_source_dated_without_a_time_takes_the_saves_time_and_reports_nothing():
    """D-96: a worker has no clock, so it writes the date and the save the time."""
    intake = _stamped(
        "2026-06-01", "2026-06-02", created=dt.datetime(2026, 6, 1, 23, 50, tzinfo=dt.UTC)
    )
    assert [s.retrieved_at for s in intake.result.sources] == [SAVED, SAVED]
    assert _codes(intake) == set()


def test_a_date_outside_the_brief_and_the_save_is_a_repair():
    intake = _stamped("2026-06-03", "2026-05-30", created=dt.datetime(2026, 6, 1, 8, tzinfo=dt.UTC))
    assert [s.retrieved_at for s in intake.result.sources] == [SAVED, SAVED]
    assert _codes(intake) == {"worker_retrieved_at_outside_the_run"}
    assert [(r.was, r.now) for r in intake.result.repairs] == [
        ("2026-06-03", "2026-06-02T09:30:00Z"),
        ("2026-05-30", "2026-06-02T09:30:00Z"),
    ]


def test_a_time_the_worker_wrote_is_kept():
    intake = _stamped("2026-06-01T08:00:00Z")
    assert intake.result.sources[0].retrieved_at == dt.datetime(2026, 6, 1, 8, tzinfo=dt.UTC)
    assert _codes(intake) == set()


@pytest.mark.parametrize(
    ("schedule", "warned"),
    [("Nov-Mar Tu-Su 10:00-17:00", False), ("Nov-Mar Tu-Su 10:00-17:00; SH off", True)],
)
def test_a_schedule_the_tool_cannot_read_is_kept_and_warned(schedule, warned):
    """D-04, D-109: unknown on every other date, the hours' value standing for the brief's."""
    hours = {"status": "confirmed", "source_ids": ["s1"], "value": "10-17", "schedule": schedule}
    intake = _read(
        {
            "worker": "research-sights",
            "task": "t",
            "candidates": [_candidate(claims={"hours": hours})],
            "sources": [_official()],
        },
        brief=_brief(_briefed(claims=["hours"])),
    )

    assert intake.result.candidates[0].claims["hours"].schedule == schedule
    assert ("worker_schedule_unreadable" in _codes(intake)) == warned


def test_a_field_outside_the_model_holding_nothing_is_dropped_and_one_holding_a_value_refused():
    """D-96: a recorded run's sights result was refused for four null or empty extras."""
    payload = {
        "worker": "research-sights",
        "task": "t",
        "extra_note": None,
        "candidates": [_candidate(cluster=None, dates=[], notes_extra="")],
    }

    intake = _read(payload)

    dropped = [r for r in intake.result.repairs if r.code == "worker_empty_extra_dropped"]
    assert sorted(r.field for r in dropped) == [
        "candidates.0.cluster",
        "candidates.0.dates",
        "candidates.0.notes_extra",
        "extra_note",
    ]
    issue = next(i for i in intake.issues if i.code == "worker_empty_extra_dropped")
    assert issue.severity == "info"

    with pytest.raises(ValidationError, match="extra_forbidden"):
        _read({**payload, "candidates": [_candidate(cluster="north")]})
