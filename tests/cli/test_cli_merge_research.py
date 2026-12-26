"""Tests for merge-research and query-research."""

from __future__ import annotations

import json
from pathlib import Path

from helpers.cli_helpers import (
    _found,
    _issue,
    _issue_codes,
    _run,
    _searched_run,
    _selected,
    _write,
)

from gpx_to_trip.constants.research import MERGED_CANDIDATES, RESEARCH_PLAN, WORKER_RESULT
from gpx_to_trip.models.research import (
    Candidate,
    ClaimFinding,
    FailedResearch,
    MergedCandidates,
    WorkerResult,
)
from gpx_to_trip.models.sources import Source
from gpx_to_trip.research import merge
from gpx_to_trip.run_inputs import document_read
from gpx_to_trip.runs import open_run
from gpx_to_trip.types.research import Researched
from gpx_to_trip.types.result import EXIT_INPUT_ERROR, EXIT_OK


def _save_result(capsys, tmp_path, run: str, result: WorkerResult, name: str = "worker.json"):
    path = tmp_path / name
    path.write_text(result.model_dump_json(indent=2), encoding="utf-8")
    return _run(capsys, "save-worker-result", str(path), "--run", run)


def _researched_run(capsys, tmp_path) -> str:
    """A run with a research plan and two workers' results already saved."""
    run = _discovery_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _research_plan())
    _save_result(
        capsys,
        tmp_path,
        run,
        _worker_result(
            worker="research-sights",
            task="Sights worth the detour",
            candidates=[
                _researched(
                    name="Zamek Ksiaz",
                    source_ids=["s1"],
                    notes="Open 09-17",
                    claims={
                        "identity": ClaimFinding(
                            status="confirmed", value="as found", source_ids=["s1"]
                        )
                    },
                )
            ],
            sources=[Source(id="s1", title="Operator's own site", tier="official")],
        ),
        name="sights.json",
    )
    _save_result(
        capsys,
        tmp_path,
        run,
        _worker_result(
            worker="research-services",
            task="The one shop the gap turns on",
            candidates=[
                Candidate(
                    name="Sklep spozywczy",
                    kind="resupply",
                    osm_type="node",
                    osm_id=22,
                    at_km=30.0,
                    source_ids=["s2"],
                    claims={
                        "hours": ClaimFinding(
                            status="confirmed", value="as found", source_ids=["s2"]
                        )
                    },
                )
            ],
            sources=[Source(id="s2", title="Shop's own page", tier="official")],
        ),
        name="services.json",
    )
    return run


def _researched_at(path: Path) -> Researched:
    return merge.researched(MergedCandidates.model_validate_json(path.read_text("utf-8")))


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


def _plan_without_services_candidates() -> dict:
    document = _research_plan(notes="Food plentiful along the route; no service is a dependency.")
    document["topics"][1]["candidates"] = []
    return document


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


def _write_result(tmp_path, result: WorkerResult):
    path = tmp_path / "worker.json"
    path.write_text(result.model_dump_json(indent=2), encoding="utf-8")
    return path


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


def _second_pass(**overrides) -> dict:
    """One sights topic over the shop, with nothing stated: the budget fills it."""
    document = {
        "day": 1,
        "from_km": 25.0,
        "to_km": 35.0,
        "topics": [
            {
                "name": "sights",
                "worker": "research-sights",
                "depth": "deep",
                "claims": ["hours"],
                "candidates": [{"osm_type": "node", "osm_id": 22}],
            }
        ],
    }
    document.update(overrides)
    return document


def test_merge_research_joins_two_results_on_the_osm_reference(capsys, tmp_path):
    run = _researched_run(capsys, tmp_path)

    code, envelope = _run(capsys, "merge-research", "--run", run)

    assert code == EXIT_OK
    data = envelope["data"]
    assert data["candidates"] == 2
    assert data["findings"] == 2
    merged = json.loads(Path(data["path"]).read_text(encoding="utf-8"))
    assert [candidate["osm_id"] for candidate in merged["candidates"]] == [11, 22]
    assert merged["run_id"] == Path(run).name
    assert Path(data["path"]).name == "merged-candidates-v1.json"


def test_every_research_document_has_a_manifest_row_naming_what_it_came_from(capsys, tmp_path):
    """D-45: result -> plan -> places is read off the rows."""
    run = _researched_run(capsys, tmp_path)
    _run(capsys, "merge-research", "--run", run)
    opened = open_run(run)

    (plan,) = opened.documents(RESEARCH_PLAN)
    results = opened.documents(WORKER_RESULT)
    (merged,) = opened.documents(MERGED_CANDIDATES)

    places = opened.latest_document("places")["path"]
    assert places in plan["derived_from"]
    assert {row["discriminator"] for row in results} == {"research-sights", "research-services"}
    assert all(plan["path"] in row["derived_from"] for row in results)
    assert merged["numbering"] == "version"
    assert {row["path"] for row in results} | {plan["path"], places} <= set(merged["derived_from"])


def test_the_merged_file_is_what_a_weight_reads_research_from(capsys, tmp_path):
    """Task 3's join: the references a candidate weight counts (D-32, D-37)."""
    run = _researched_run(capsys, tmp_path)

    _, envelope = _run(capsys, "merge-research", "--run", run)

    path = Path(envelope["data"]["path"])
    assert document_read(open_run(run), MERGED_CANDIDATES).path == path
    weighed = _researched_at(path)
    assert weighed.references == frozenset({("node", 11), ("node", 22)})
    assert weighed.without_a_source == []
    assert weighed.to_dict(path)["counted"] == ["node/11", "node/22"]


def test_a_finding_citing_no_source_is_not_counted_as_research(capsys, tmp_path):
    """A claim with no record behind it established nothing checkable (D-17)."""
    run = _discovery_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _plan_without_services_candidates())
    _save_result(
        capsys,
        tmp_path,
        run,
        _worker_result(
            worker="research-sights",
            task="Sights worth the detour",
            candidates=[_researched(name="Zamek Ksiaz", source_ids=[], notes="Looks closed.")],
            sources=[],
        ),
        name="sights.json",
    )

    _, envelope = _run(capsys, "merge-research", "--run", run)

    weighed = _researched_at(Path(envelope["data"]["path"]))
    assert weighed.references == frozenset()
    assert weighed.without_a_source == ["Zamek"]


def test_a_merged_candidate_is_named_by_discovery_not_by_the_worker(capsys, tmp_path):
    """The worker's spelling stays on its finding and never names a stop."""
    run = _researched_run(capsys, tmp_path)

    _, envelope = _run(capsys, "merge-research", "--run", run)

    merged = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
    sight = merged["candidates"][0]
    assert sight["name"] == "Zamek"
    assert sight["name_from"] == "discovery"
    assert sight["at_km"] == 12.0
    assert sight["categories"] == ["attraction"]
    assert sight["findings"][0]["name_as_returned"] == "Zamek Ksiaz"


def test_a_finding_carries_the_claims_its_topic_was_given(capsys, tmp_path):
    run = _researched_run(capsys, tmp_path)

    _, envelope = _run(capsys, "merge-research", "--run", run)

    merged = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
    finding = merged["candidates"][0]["findings"][0]
    assert finding["topic"] == "sights"
    assert finding["asked"] == ["identity", "access"]
    assert merged["research_plan"].endswith("research-plan-001.json")


def test_two_workers_on_one_place_become_one_candidate_citing_both(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _research_plan())
    for worker, source in (("research-sights", "s1"), ("research-services", "s2")):
        _save_result(
            capsys,
            tmp_path,
            run,
            _worker_result(
                worker=worker,
                task=f"{worker}'s brief",
                candidates=[_researched(source_ids=[source])],
                sources=[Source(id=source, title=f"{worker}'s source", tier="official")],
            ),
            name=f"{worker}.json",
        )

    code, envelope = _run(capsys, "merge-research", "--run", run)

    assert code == EXIT_OK
    assert envelope["data"]["candidates"] == 1
    assert envelope["data"]["researched_by_two_topics"] == 1
    merged = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
    candidate = merged["candidates"][0]
    # Both cited, in the order the results were read.
    assert sorted(candidate["source_ids"]) == ["s1", "s2"]
    assert sorted(finding["topic"] for finding in candidate["findings"]) == [
        "services",
        "sights",
    ]
    assert "merged_candidate_researched_twice" in _issue_codes(envelope)


def test_an_unpositioned_candidate_keeps_the_workers_name_and_is_reported(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _plan_without_services_candidates())
    _save_result(
        capsys,
        tmp_path,
        run,
        _worker_result(
            worker="research-sights",
            task="Sights worth the detour",
            candidates=[Candidate(name="Museum the operator mentions", source_ids=["s1"])],
            sources=[Source(id="s1", title="Operator's own site", tier="official")],
        ),
    )

    _, envelope = _run(capsys, "merge-research", "--run", run)

    assert envelope["data"]["unpositioned"] == 1
    merged = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
    candidate = merged["candidates"][0]
    assert candidate["name_from"] == "worker"
    assert candidate["at_km"] is None
    assert _issue(envelope, "merged_candidate_unpositioned")["severity"] == "warning"


def test_merging_without_a_research_plan_says_the_claims_are_unknown(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    _save_result(
        capsys,
        tmp_path,
        run,
        _worker_result(
            worker="research-sights",
            task="Sights worth the detour",
            candidates=[_researched()],
            sources=[Source(id="s1", title="Operator's own site", tier="official")],
        ),
    )

    code, envelope = _run(capsys, "merge-research", "--run", run)

    assert code == EXIT_OK
    assert "merged_without_research_plan" in _issue_codes(envelope)
    merged = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
    assert merged["candidates"][0]["findings"][0]["asked"] == []


def test_a_worker_owning_no_topic_is_reported(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _plan_without_services_candidates())
    _save_result(capsys, tmp_path, run, _worker_result(), name="sights.json")
    _save_result(
        capsys,
        tmp_path,
        run,
        _worker_result(
            worker="research-elsewhere",
            task="Something nobody planned",
            candidates=[_researched()],
            sources=[Source(id="s1", title="Operator's own site", tier="official")],
        ),
    )

    _, envelope = _run(capsys, "merge-research", "--run", run)

    issue = _issue(envelope, "merged_worker_without_topic")
    assert issue["detail"]["workers"] == ["research-elsewhere"]


def test_the_merge_reports_what_each_topic_spent_against_its_quota(capsys, tmp_path):
    """Neither worker borrowing from the other is two figures, not a sentence."""
    run = _discovery_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _research_plan())
    _save_result(
        capsys,
        tmp_path,
        run,
        _worker_result(
            worker="research-sights",
            task="Sights worth the detour",
            candidates=[_researched()],
            sources=[Source(id="s1", title="Operator's own site", tier="official")],
            retrievals_spent=10,
        ),
        name="sights.json",
    )
    _save_result(
        capsys,
        tmp_path,
        run,
        _worker_result(
            worker="research-services",
            task="The one shop the gap turns on",
            failed_research=[FailedResearch(what="The shop has no page of its own.")],
            retrievals_spent=3,
        ),
        name="services.json",
    )

    _, envelope = _run(capsys, "merge-research", "--run", run)

    spend = {row["worker"]: row for row in envelope["data"]["spend"]}
    assert spend["research-sights"]["spent"] == 10
    assert spend["research-sights"]["quota"] == 12
    assert spend["research-services"]["spent"] == 3
    assert spend["research-services"]["quota"] == 5
    assert "research_cap_reached" not in _issue_codes(envelope)


def test_reaching_the_cap_is_reported_as_a_declared_limit(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    document = _plan_without_services_candidates()
    document["retrieval_cap"] = 12
    document["topics"][0]["retrieval_quota"] = 7
    _save_research_plan(capsys, tmp_path, run, document)
    _save_result(
        capsys,
        tmp_path,
        run,
        _worker_result(
            worker="research-sights",
            task="Sights worth the detour",
            candidates=[_researched()],
            sources=[Source(id="s1", title="Operator's own site", tier="official")],
            retrievals_spent=12,
        ),
    )

    _, envelope = _run(capsys, "merge-research", "--run", run)

    issue = _issue(envelope, "research_cap_reached")
    assert issue["severity"] == "warning"
    assert issue["detail"]["spent"] == 12
    assert issue["detail"]["cap"] == 12
    assert "stays a lead" in issue["message"]


def test_an_unreported_spend_leaves_the_runs_cost_unknown(capsys, tmp_path):
    run = _researched_run(capsys, tmp_path)

    _, envelope = _run(capsys, "merge-research", "--run", run)

    issue = _issue(envelope, "research_spend_partly_unreported")
    assert issue["detail"]["workers"] == ["research-services", "research-sights"]
    assert "research_cap_reached" not in _issue_codes(envelope)


def test_merge_research_with_no_results_is_an_input_error(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)

    code, envelope = _run(capsys, "merge-research", "--run", run)

    assert code == EXIT_INPUT_ERROR
    assert envelope["issues"][0]["code"] == "no_worker_results"


def test_merge_research_does_not_merge_its_own_artifacts(capsys, tmp_path):
    """The research plan and an earlier merged list are not worker results."""
    run = _researched_run(capsys, tmp_path)
    _run(capsys, "merge-research", "--run", run)

    _, envelope = _run(capsys, "merge-research", "--run", run)

    assert len(envelope["data"]["results"]) == 2
    # Had it read its own list, the merge would differ; it equals the first, so
    # no version is written (D-44).
    assert envelope["data"]["version"] == 1
    assert Path(envelope["data"]["path"]).name == "merged-candidates-v1.json"
    assert "revision_unchanged" in {issue["code"] for issue in envelope["issues"]}


def test_merge_research_records_the_call_in_the_run(capsys, tmp_path):
    run = _researched_run(capsys, tmp_path)

    _run(capsys, "merge-research", "--run", run)

    assert "merge-research" in (Path(run) / "events.jsonl").read_text(encoding="utf-8")


def test_a_not_delegated_outcome_merges_beside_a_worker_s_result(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _plan_without_services_candidates())
    result = _worker_result(
        candidates=[_researched()],
        sources=[Source(id="s1", title="Municipal heritage register", tier="official")],
        retrievals_spent=3,
    )
    _run(capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run)

    code, envelope = _run(capsys, "merge-research", "--run", run)

    assert code == EXIT_OK, envelope["message"]
    assert "2 worker results" in envelope["message"]


def test_a_sourced_visit_time_reaches_the_merged_candidate(capsys, tmp_path):
    """P8: the worker's own figure has somewhere to live, with the source that gave it."""
    run = _discovery_run(capsys, tmp_path)
    minutes = ClaimFinding(status="confirmed", source_ids=["s1"], value=90.0)
    _save_result(
        capsys,
        tmp_path,
        run,
        _worker_result(
            candidates=[
                _researched(
                    claims={"visit_minutes": minutes},
                    notes="The operator's own page says allow 90 minutes.",
                )
            ],
            sources=[Source(id="s1", title="Operator's own site", tier="official")],
        ),
    )

    code, envelope = _run(capsys, "merge-research", "--run", run)

    assert code == EXIT_OK
    merged = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
    candidate = merged["candidates"][0]
    assert candidate["claims"]["visit_minutes"] == minutes.model_dump(mode="json")
    assert envelope["data"]["claims"] == {"visit_minutes": {"confirmed": 1}}
    assert candidate["findings"][0]["claims"]["visit_minutes"]["value"] == 90.0


def test_a_visit_time_nobody_established_says_so(capsys, tmp_path):
    """Looked and found no figure is an answer; it is not a visit of no length."""
    run = _discovery_run(capsys, tmp_path)
    _save_result(
        capsys,
        tmp_path,
        run,
        _worker_result(
            candidates=[
                _researched(
                    claims={"visit_minutes": ClaimFinding(status="not_found")},
                    notes="No source gives a duration.",
                )
            ],
            sources=[Source(id="s1", title="Municipal heritage register", tier="official")],
        ),
    )

    _, envelope = _run(capsys, "merge-research", "--run", run)

    candidate = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))[
        "candidates"
    ][0]
    assert candidate["claims"]["visit_minutes"]["status"] == "not_found"
    assert candidate["claims"]["visit_minutes"]["value"] is None


def test_two_workers_disagreeing_on_a_visit_time_contradict_it(capsys, tmp_path):
    """The merge does not pick between workers; each figure stays on its finding."""
    run = _discovery_run(capsys, tmp_path)
    for worker, minutes, name in (
        ("research-sights", 90.0, "sights.json"),
        ("research-services", 20.0, "services.json"),
    ):
        _save_result(
            capsys,
            tmp_path,
            run,
            _worker_result(
                worker=worker,
                candidates=[
                    _researched(
                        claims={
                            "visit_minutes": ClaimFinding(
                                status="confirmed", source_ids=["s1"], value=minutes
                            )
                        }
                    )
                ],
                sources=[Source(id="s1", title="Operator's own site", tier="official")],
            ),
            name=name,
        )

    _, envelope = _run(capsys, "merge-research", "--run", run)

    candidate = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))[
        "candidates"
    ][0]
    assert candidate["claims"]["visit_minutes"] == {
        "status": "contradicted",
        "source_ids": ["s1"],
        "value": None,
    }
    assert envelope["data"]["claims"] == {"visit_minutes": {"contradicted": 1}}
    assert _issue(envelope, "merged_claim_contradicted")["detail"]["total"] == 1
    assert sorted(f["claims"]["visit_minutes"]["value"] for f in candidate["findings"]) == [
        20.0,
        90.0,
    ]


def test_the_merge_joins_each_result_to_its_own_plans_topic(capsys, tmp_path):
    """A recorded run: after plan 2, plan 1's services result read as owning no topic."""
    run = _researched_run(capsys, tmp_path)  # plan 1: sights on 11, services on 22
    _save_research_plan(capsys, tmp_path, run, _second_pass())
    _save_result(
        capsys,
        tmp_path,
        run,
        _worker_result(
            worker="research-sights",
            task="The shop in the afternoon",
            brief="workers/brief-research-sights-v2.json",
            candidates=[_researched(name="Sklep", osm_id=22, at_km=30.0, source_ids=["s3"])],
            sources=[Source(id="s3", title="Shop's own page", tier="official")],
            retrievals_spent=2,
        ),
        name="sights-2.json",
    )

    _, envelope = _run(capsys, "merge-research", "--run", run)

    assert "merged_worker_without_topic" not in _issue_codes(envelope)
    merged = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
    claims = {
        (c["osm_id"], f["worker"]): f["asked"] for c in merged["candidates"] for f in c["findings"]
    }
    assert claims[(11, "research-sights")] == _research_plan()["topics"][0]["claims"]
    assert claims[(22, "research-sights")] == ["hours"]
    assert claims[(22, "research-services")] == ["hours"]


def test_the_worker_contract_is_not_merged_as_a_result(capsys, tmp_path):
    run = _researched_run(capsys, tmp_path)

    code, envelope = _run(capsys, "merge-research", "--run", run)

    assert code == EXIT_OK
    assert len(envelope["data"]["results"]) == 2


def test_a_plan_still_being_answered_is_named_and_the_rest_merges(capsys, tmp_path):
    """A recorded run: pass 2's sights result was refused, and the merge took pass 1's.
    The store now merges what is saved and names plan 2 as open (D-109); adjust-variant
    and validate-plan hold the day back (D-71)."""
    run = _researched_run(capsys, tmp_path)
    _run(capsys, "merge-research", "--run", run)
    _save_research_plan(capsys, tmp_path, run, _plan_without_services_candidates())

    code, envelope = _run(capsys, "merge-research", "--run", run)

    assert code == EXIT_OK, envelope["message"]
    assert envelope["data"]["open"] == [{"research_plan": 2, "day": 1, "topics": ["sights"]}]
    assert "research_plan_open" in _issue_codes(envelope)
    merged = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
    assert merged["open"] == envelope["data"]["open"]


def test_a_second_pass_answered_in_full_merges_with_the_first(capsys, tmp_path):
    """Research across passes is still one register (D-64); only the gate is new."""
    run = _researched_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _plan_without_services_candidates())
    _save_result(capsys, tmp_path, run, _worker_result(), name="sights-2.json")

    code, envelope = _run(capsys, "merge-research", "--run", run)

    assert code == EXIT_OK, envelope["message"]
    assert len(envelope["data"]["results"]) == 4  # two from pass 1, two from pass 2


def test_two_topics_with_no_candidates_both_save_and_merge(capsys, tmp_path):
    """The second topic crashed after the plan was saved."""
    run = _discovery_run(capsys, tmp_path)
    document = _research_plan(notes="Nothing on this route turns on research.")
    for topic in document["topics"]:
        topic["candidates"] = []

    code, envelope = _save_research_plan(capsys, tmp_path, run, document)

    assert code == EXIT_OK, envelope["message"]
    saved = envelope["data"]["not_delegated"]
    assert [entry["worker"] for entry in saved] == ["research-sights", "research-services"]
    assert all(Path(entry["path"]).is_file() for entry in saved)
    code, merged = _run(capsys, "merge-research", "--run", run)
    assert code == EXIT_OK, merged["message"]
    assert "2 worker results" in merged["message"]


def test_a_dated_claim_is_merged_under_the_date_its_brief_asked(capsys, tmp_path):
    """D-109: the date is the brief's, read by the merge, never the worker's."""
    run = _researched_run(capsys, tmp_path)
    _, undated = _run(capsys, "merge-research", "--run", run)
    # The run's request fixes no start date: the shop's hours hold on no date known.
    assert "merged_claim_undated" in _issue_codes(undated)
    # A brief for a dated request, as save-research-plan writes it.
    path = Path(run) / "workers" / "brief-research-services-v1.json"
    brief = json.loads(path.read_text(encoding="utf-8"))
    brief["ride_date"] = "2027-06-05"
    path.write_text(json.dumps(brief), encoding="utf-8")

    code, envelope = _run(capsys, "merge-research", "--run", run)

    assert code == EXIT_OK, envelope["message"]
    assert "merged_claim_undated" not in _issue_codes(envelope)
    merged = MergedCandidates.model_validate_json(
        Path(envelope["data"]["path"]).read_text(encoding="utf-8")
    )
    shop = next(c for c in merged.candidates if c.osm_id == 22)
    ride_date = shop.findings[0].on[0]
    assert ride_date.isoformat() == brief["ride_date"]
    assert shop.claim_on("hours", ride_date).status == "confirmed"
    assert "hours" not in shop.claims
