"""Tests for save-worker-result."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from helpers.cli_helpers import (
    _found,
    _issue,
    _issue_codes,
    _new_run,
    _run,
    _run_exiting,
    _searched_run,
    _selected,
    _write,
)

from gpx_to_trip.models.research import Candidate, ClaimFinding, FailedResearch, WorkerResult
from gpx_to_trip.models.sources import Source
from gpx_to_trip.types.result import EXIT_CHECKS_FAILED, EXIT_INPUT_ERROR, EXIT_OK


def _discovery_run(capsys, tmp_path, rank: bool = True) -> str:
    """A run whose discovery pass found one attraction and one shop, ranked for day 1.

    Ranked because a research plan selects from a ranking (D-78);
    ``rank=False`` is the run that has none.
    """
    run = _searched_run(
        capsys,
        tmp_path,
        None,
        [
            _found("Zamek", 12.0, category="attraction", osm_id=11),
            _found("Sklep", 30.0, category="food", osm_id=22),
            _found(None, 31.0, category="water", osm_id=33, tags={"amenity": "drinking_water"}),
        ],
        {"attraction": 2500.0, "food": 300.0, "water": 300.0},
    )
    if rank:
        _selected(capsys, tmp_path, run)
        _run(capsys, "rank-candidates", "--run", run)
    return run


def _research_plan(**overrides) -> dict:
    document = {
        "day": 1,
        "from_km": 0.0,
        "to_km": 64.7,
        "topics": [
            {
                "name": "sights",
                "worker": "research-sights",
                "depth": "deep",
                "retrieval_quota": 12,
                "claims": ["identity", "access"],
                "candidates": [{"osm_type": "node", "osm_id": 11, "note": "the one detour"}],
            },
            {
                "name": "services",
                "worker": "research-services",
                "depth": "shallow",
                "retrieval_quota": 5,
                "claims": ["hours"],
                "candidates": [{"osm_type": "node", "osm_id": 22}],
            },
        ],
    }
    document.update(overrides)
    return document


def _save_research_plan(capsys, tmp_path, run: str, document: dict):
    path = _write(tmp_path / "research-plan.json", document)
    return _run(capsys, "save-research-plan", path, "--run", run)


def _worker_result(**overrides) -> WorkerResult:
    defaults = {
        "worker": "research-sights",
        "task": "Historic sites near the route",
        "candidates": [],
        "sources": [],
        "uncertainties": [],
        "failed_research": [],
        "budget_note": None,
    }
    return WorkerResult(**{**defaults, **overrides})


def _write_payload(tmp_path: Path, payload: dict) -> Path:
    path = tmp_path / "worker.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def _write_result(tmp_path, result: WorkerResult):
    path = tmp_path / "worker.json"
    path.write_text(result.model_dump_json(indent=2), encoding="utf-8")
    return path


# Every claim _research_plan's sights topic asks, answered: a result that
# leaves one out is reported (worker_claim_unreported).
_SIGHTS_ANSWERED = {
    "identity": ClaimFinding(status="confirmed", source_ids=["s1"], value="a castle"),
    "access": ClaimFinding(status="not_found"),
}


def _researched(**overrides) -> Candidate:
    """A candidate joined back to discovery, which is how one normally comes back."""
    defaults = {
        "name": "Castle",
        "kind": "attraction",
        "osm_type": "node",
        "osm_id": 11,
        "at_km": 12.0,
        "source_ids": ["s1"],
    }
    return Candidate(**{**defaults, **overrides})


def test_a_worker_cannot_claim_it_was_not_delegated(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    result = _worker_result(delegated=False, retrievals_spent=0)

    code, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )

    assert code != EXIT_OK
    assert "worker_result_claims_not_delegated" in [i["code"] for i in envelope["issues"]]


def test_save_worker_result_writes_it_into_the_run(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    result = _worker_result(
        candidates=[_researched()],
        sources=[Source(id="s1", title="Municipal heritage register", tier="official")],
    )
    code, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )
    assert code == EXIT_OK
    assert envelope["data"]["candidates"] == 1
    assert envelope["data"]["sources"] == 1
    assert Path(envelope["data"]["path"]).is_file()
    assert Path(envelope["data"]["path"]).name == "worker-result-research-sights-001.json"


def test_the_saved_response_carries_these_fields(capsys, tmp_path):
    """What a caller reads back from a save, named so a change to it is seen."""
    run = _discovery_run(capsys, tmp_path)
    result = _worker_result(
        candidates=[_researched()],
        sources=[Source(id="s1", title="Municipal heritage register", tier="official")],
    )

    code, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )

    assert code == EXIT_OK
    assert set(envelope["data"]) == {
        "path",
        "worker",
        "task",
        "candidates",
        "sources",
        "carried_sources",
        "uncertainties",
        "failed_research",
        "places_read",
        "retrievals_spent",
        "topic",
        "retrieval_quota",
        "cost",
        "spend",
        "brief",
        "budget_note",
        "note",
    }
    assert set(envelope["data"]["cost"]) == {"retrievals_spent", "elapsed_since_plan_s"}
    assert envelope["message"].startswith("Saved 'research-sights'")


def test_a_candidate_naming_a_place_the_run_never_discovered_is_refused(capsys, tmp_path):
    """Null is how a worker says discovery did not have a place; a wrong id is a fault."""
    run = _discovery_run(capsys, tmp_path)
    result = _worker_result(
        candidates=[_researched(osm_id=999)],
        sources=[Source(id="s1", title="Municipal heritage register", tier="official")],
    )

    code, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )

    assert code == EXIT_CHECKS_FAILED
    issue = _issue(envelope, "worker_candidate_not_discovered")
    assert issue["detail"]["references"] == ["node/999"]
    assert "never discovered" in envelope["message"]
    assert not list((Path(run) / "workers").glob("*.json"))


def test_a_position_without_an_osm_reference_is_refused(capsys, tmp_path):
    """The position would be a figure the run never measured."""
    run = _discovery_run(capsys, tmp_path)
    result = _worker_result(
        candidates=[Candidate(name="Roadside chapel", at_km=18.0, source_ids=["s1"])],
        sources=[Source(id="s1", title="Parish site", tier="official")],
    )

    code, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )

    assert code == EXIT_CHECKS_FAILED
    assert "worker_candidate_positioned_without_identity" in _issue_codes(envelope)
    assert not list((Path(run) / "workers").glob("*.json"))


def test_a_candidate_discovery_never_positioned_is_saved_with_a_warning(capsys, tmp_path):
    """A worker may return something the discovery pass did not have."""
    run = _discovery_run(capsys, tmp_path)
    result = _worker_result(
        candidates=[Candidate(name="Museum the operator mentions", source_ids=["s1"])],
        sources=[Source(id="s1", title="Operator's own site", tier="official")],
    )

    code, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )

    assert code == EXIT_OK
    issue = _issue(envelope, "worker_candidate_unpositioned")
    assert issue["severity"] == "warning"
    assert Path(envelope["data"]["path"]).is_file()


def test_a_reference_is_refused_when_there_is_nothing_to_check_it_against(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    result = _worker_result(
        candidates=[_researched()],
        sources=[Source(id="s1", title="Municipal heritage register", tier="official")],
    )

    code, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )

    assert code == EXIT_CHECKS_FAILED
    assert "worker_candidate_unverifiable_reference" in _issue_codes(envelope)


def test_half_an_osm_reference_is_rejected_by_the_model(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    payload = json.loads(
        _worker_result(failed_research=[FailedResearch(what="x")]).model_dump_json()
    )
    payload["candidates"] = [{"name": "Castle", "osm_type": "node"}]
    path = tmp_path / "worker.json"
    path.write_text(json.dumps(payload), encoding="utf-8")

    code, envelope = _run(capsys, "save-worker-result", str(path), "--run", run)

    assert code == EXIT_INPUT_ERROR
    assert "osm_type and osm_id are given together" in envelope["issues"][0]["message"]


def test_save_worker_result_refuses_a_dangling_citation(capsys, tmp_path):
    """A citation pointing at nothing must not reach the run as evidence."""
    run = _discovery_run(capsys, tmp_path)
    result = _worker_result(
        candidates=[_researched(source_ids=["missing"])],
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
    run = _discovery_run(capsys, tmp_path)
    result = _worker_result(candidates=[_researched(source_ids=[])])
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
        failed_research=[
            FailedResearch(what="No candidate list was supplied, so nothing could be researched.")
        ],
        uncertainties=["Whether any historic site is near the route is unknown."],
        retrievals_spent=0,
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


def test_a_result_is_checked_against_its_topics_quota(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _research_plan())
    result = _worker_result(
        worker="research-sights",
        task="Sights worth the detour",
        candidates=[_researched(claims=_SIGHTS_ANSWERED)],
        sources=[
            Source(
                id="s1", title="Operator's own site", tier="official", candidate_refs=["node/11"]
            )
        ],
        retrievals_spent=9,
    )

    code, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )

    assert code == EXIT_OK
    assert envelope["status"] == "ok"
    assert envelope["data"]["retrievals_spent"] == 9
    assert envelope["data"]["topic"] == "sights"
    assert envelope["data"]["retrieval_quota"] == 12


def test_a_worker_over_its_quota_is_saved_and_reported(capsys, tmp_path):
    """The retrievals are already spent; refusing would lose the record of them."""
    run = _discovery_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _research_plan())
    result = _worker_result(
        worker="research-sights",
        task="Sights worth the detour",
        candidates=[_researched()],
        sources=[Source(id="s1", title="Operator's own site", tier="official")],
        retrievals_spent=14,
    )

    code, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )

    assert code == EXIT_OK
    issue = _issue(envelope, "worker_over_its_quota")
    assert issue["severity"] == "warning"
    assert issue["detail"] == {
        "worker": "research-sights",
        "topic": "sights",
        "spent": 14,
        "quota": 12,
    }
    assert Path(envelope["data"]["path"]).is_file()


def test_an_unreported_spend_is_unknown_not_zero(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _research_plan())
    result = _worker_result(
        worker="research-sights",
        task="Sights worth the detour",
        candidates=[_researched()],
        sources=[Source(id="s1", title="Operator's own site", tier="official")],
    )

    _, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )

    assert "worker_spend_unreported" in _issue_codes(envelope)
    assert envelope["data"]["retrievals_spent"] is None


def test_save_worker_result_numbers_repeated_results(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    path = _write_result(
        tmp_path, _worker_result(failed_research=[FailedResearch(what="nothing found")])
    )

    _run(capsys, "save-worker-result", str(path), "--run", run)
    _, second = _run(capsys, "save-worker-result", str(path), "--run", run)

    assert Path(second["data"]["path"]).name == "worker-result-research-sights-002.json"
    assert (Path(run) / "workers" / "worker-result-research-sights-001.json").is_file()


def test_save_worker_result_rejects_an_unknown_field(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    payload = json.loads(
        _worker_result(failed_research=[FailedResearch(what="x")]).model_dump_json()
    )
    payload["confidence"] = 0.9
    path = tmp_path / "worker.json"
    path.write_text(json.dumps(payload), encoding="utf-8")

    code, envelope = _run(capsys, "save-worker-result", str(path), "--run", run)
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_plan"}
    # A recorded run: the shared refusal called every input "the plan file".
    assert "plan file" not in envelope["issues"][0]["message"]


def test_save_worker_result_records_the_call_in_the_run(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    path = _write_result(
        tmp_path, _worker_result(failed_research=[FailedResearch(what="nothing found")])
    )
    _run(capsys, "save-worker-result", str(path), "--run", run)
    assert "save-worker-result" in (Path(run) / "events.jsonl").read_text(encoding="utf-8")


def test_save_worker_result_requires_a_run(capsys, tmp_path):
    path = _write_result(tmp_path, _worker_result(failed_research=[FailedResearch(what="x")]))
    code, envelope = _run_exiting(capsys, "save-worker-result", str(path))
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_arguments"}


def test_a_citation_resolves_against_the_run_s_own_discovery_register(capsys, tmp_path):
    """A recorded refusal: a brief handed over the discovery query's source id."""
    run = _discovery_run(capsys, tmp_path)
    result = _worker_result(
        candidates=[_researched(source_ids=["osm-attraction-1", "s1"])],
        sources=[Source(id="s1", title="Operator's own site", tier="official")],
    )

    code, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )

    assert code == EXIT_OK
    assert "worker_citation_resolved_from_the_run" in _issue_codes(envelope)
    assert envelope["data"]["carried_sources"] == ["osm-attraction-1"]


def test_the_carried_record_is_copied_into_the_saved_result(capsys, tmp_path):
    """Self-contained is what D-17 was written for, and the worker did not retype it."""
    run = _discovery_run(capsys, tmp_path)
    result = _worker_result(
        candidates=[_researched(source_ids=["osm-attraction-1"])],
        failed_research=[FailedResearch(what="Nothing found for the fort")],
    )

    _, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )

    saved = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
    carried = next(source for source in saved["sources"] if source["id"] == "osm-attraction-1")
    # Verbatim from the register: this step does not rewrite another's record.
    assert carried["tier"] == "crowd_sourced"
    assert carried["title"] == "OpenStreetMap attraction data near the route"
    assert envelope["data"]["sources"] == 1


def test_a_worker_s_own_record_of_the_query_is_not_overwritten(capsys, tmp_path):
    """Its status is a statement about its own research, and it keeps it."""
    run = _discovery_run(capsys, tmp_path)
    result = _worker_result(
        candidates=[_researched(source_ids=["osm-attraction-1"])],
        sources=[
            Source(
                id="osm-attraction-1",
                title="OpenStreetMap, handed over by the brief",
                tier="crowd_sourced",
                status="conflicting",
            )
        ],
    )

    _, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )

    saved = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
    assert [source["status"] for source in saved["sources"]] == ["conflicting"]
    assert envelope["data"]["carried_sources"] == []
    assert "worker_citation_resolved_from_the_run" not in _issue_codes(envelope)


def test_an_id_in_neither_the_result_nor_the_register_is_still_refused(capsys, tmp_path):
    """Resolving against the run widens where a citation may resolve, not whether."""
    run = _discovery_run(capsys, tmp_path)
    result = _worker_result(candidates=[_researched(source_ids=["osm-attraction-9"])])

    code, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )

    assert code == EXIT_CHECKS_FAILED
    assert envelope["data"] is None
    assert _issue(envelope, "worker_source_ids_resolve")["severity"] == "error"
    assert (
        "nor in this run's own discovery register"
        in _issue(envelope, "worker_source_ids_resolve")["message"]
    )


def test_a_result_reports_its_cost(capsys, tmp_path):
    """P7: what a result cost is recorded, not only the quota it had."""
    run = _new_run(capsys, tmp_path)
    result = _worker_result(
        candidates=[],
        failed_research=[FailedResearch(what="Nothing was found near the route.")],
        retrievals_spent=3,
    )

    code, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )

    assert code == EXIT_OK
    assert envelope["data"]["cost"] == {
        "retrievals_spent": 3,
        # No research plan in this run, so nothing bounds the duration.
        "elapsed_since_plan_s": None,
    }
    assert "worker_cost_unreported" not in _issue_codes(envelope)


@pytest.mark.parametrize("field", ["runtime_s", "tokens"])
def test_a_result_stating_a_retired_cost_field_is_refused(capsys, tmp_path, field):
    """A recorded run: a dispatcher's clock and the plan gap agreed within 3 s.

    So one duration stays, the tool's, and nothing fills tokens; neither is a
    field a worker can write.
    """
    run = _new_run(capsys, tmp_path)
    payload = json.loads(
        _worker_result(failed_research=[FailedResearch(what="x")]).model_dump_json()
    )
    payload[field] = 1.0

    code, envelope = _run(
        capsys, "save-worker-result", str(_write_payload(tmp_path, payload)), "--run", run
    )

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_plan"}


def test_the_run_bounds_the_duration_from_its_own_artifacts(capsys, tmp_path):
    """The gap between the brief and the result, from timestamps already in the run.

    An upper bound: it covers the briefs too, and with two workers in flight it
    covers the other one.
    """
    run = _discovery_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _research_plan())
    result = _worker_result(
        worker="research-sights",
        task="Sights worth the detour",
        candidates=[_researched(claims=_SIGHTS_ANSWERED)],
        sources=[
            Source(
                id="s1", title="Operator's own site", tier="official", candidate_refs=["node/11"]
            )
        ],
        retrievals_spent=9,
    )

    code, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )

    assert code == EXIT_OK
    assert envelope["data"]["cost"]["elapsed_since_plan_s"] == pytest.approx(0.0, abs=30.0)
    assert envelope["status"] == "ok"
    saved = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
    assert saved["elapsed_since_plan_s"] is not None


def test_a_duration_the_worker_wrote_is_replaced_by_the_tools(capsys, tmp_path):
    """The worker has no clock; a figure it wrote is not one anything measured."""
    run = _new_run(capsys, tmp_path)
    payload = json.loads(
        _worker_result(failed_research=[FailedResearch(what="x")]).model_dump_json()
    )
    payload["elapsed_since_plan_s"] = 999.0

    _, envelope = _run(
        capsys, "save-worker-result", str(_write_payload(tmp_path, payload)), "--run", run
    )

    assert envelope["data"]["cost"]["elapsed_since_plan_s"] is None


def test_a_cost_of_zero_is_not_an_unreported_one(capsys, tmp_path):
    """Zero reported and nothing reported are different answers (D-04)."""
    run = _new_run(capsys, tmp_path)
    result = _worker_result(
        candidates=[],
        failed_research=[FailedResearch(what="No candidate list was supplied.")],
        retrievals_spent=0,
    )

    _, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )

    assert "worker_spend_unreported" not in _issue_codes(envelope)
    assert envelope["data"]["cost"]["retrievals_spent"] == 0


def test_the_report_says_a_stop_whose_searches_found_nothing_was_researched(capsys, tmp_path):
    """D-109: a fruitless search is research done, so the report says nothing was found."""
    from helpers.cli_helpers import _record_request, _sound_plan

    from gpx_to_trip.models.stops import PlannedStop, StopPlacement

    run = _discovery_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _research_plan())
    result = _worker_result(
        failed_research=[FailedResearch(what="Nothing on the castle", candidate_refs=["node/11"])],
        uncertainties=["Whether the castle is open is unknown."],
    )
    code, _ = _run(capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run)
    assert code == EXIT_OK
    plan = _sound_plan()
    plan.days[0].stops = [
        PlannedStop(
            name="Zamek",
            kind="attraction",
            at_km=12.0,
            source_ids=["s1"],
            placement=StopPlacement(placed_by="decision", place_ref="node/11"),
        )
    ]
    document = _write(tmp_path / "plan.json", plan.model_dump(mode="json"))
    _record_request(run, document)
    _run(capsys, "save-plan", document, "--run", run)

    code, envelope = _run(capsys, "save-report", "--run", run)

    assert code == EXIT_OK
    written = Path(envelope["data"]["path"]).read_text(encoding="utf-8")
    assert "Researched for the place: nothing found." in written
