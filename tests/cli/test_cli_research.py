"""rank-candidates, prefetch-references, and the brief save-research-plan emits (slice 8a part 2)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from helpers.cli_helpers import _found, _issue_codes, _run, _searched_run, _write

from gpx_to_trip import prefetch as prefetch_module
from gpx_to_trip.models import Candidate, ClaimFinding, Source, WorkerBrief, WorkerResult
from gpx_to_trip.result import EXIT_CHECKS_FAILED, EXIT_OK
from gpx_to_trip.runs import open_run

SUMMARY = json.dumps(
    {"title": "Zamek", "description": "ruined castle", "extract": "Zamek is a ruined castle."}
)


def _run_with_places(capsys, tmp_path) -> str:
    return _searched_run(
        capsys,
        tmp_path,
        None,
        [
            _found(
                "Zamek",
                12.0,
                category="attraction",
                osm_id=11,
                tags={"historic": "castle", "wikipedia": "pl:Zamek"},
            ),
            _found("Pałac", 40.0, category="attraction", osm_id=12, tags={"historic": "manor"}),
            _found(
                "Krzyż", 20.0, category="attraction", osm_id=13, tags={"historic": "wayside_cross"}
            ),
            _found(None, 25.0, category="attraction", osm_id=14, tags={"tourism": "viewpoint"}),
            _found("Sklep", 30.0, category="food", osm_id=22),
        ],
        {"attraction": 2500.0, "food": 300.0},
    )


def _plan(*sights, services=()) -> dict:
    return {
        "day": 1,
        "from_km": 0.0,
        "to_km": 64.0,
        "topics": [
            {
                "name": "sights",
                "worker": "research-sights",
                "depth": "deep",
                "claims": ["identity", "access"],
                "candidates": [{"osm_type": "node", "osm_id": i} for i in sights],
            },
            {
                "name": "services",
                "worker": "research-services",
                "depth": "shallow",
                "claims": ["hours"],
                "candidates": [{"osm_type": "node", "osm_id": i} for i in services],
            },
        ],
    }


def _save_plan(capsys, tmp_path, run, document, *extra):
    path = _write(tmp_path / "research-plan.json", document)
    return _run(capsys, "save-research-plan", path, "--run", run, *extra)


@pytest.fixture
def offline_fetch(monkeypatch):
    calls: list[str] = []

    def transport(url, timeout):
        calls.append(url)
        return 200, "application/json", SUMMARY

    monkeypatch.setattr(prefetch_module, "http_get", transport)
    monkeypatch.setattr(prefetch_module, "MIN_INTERVAL_S", 0.0)
    return calls


def test_rank_candidates_writes_a_revision_over_places_with_the_cut_counted(capsys, tmp_path):
    run = _run_with_places(capsys, tmp_path)

    code, envelope = _run(capsys, "rank-candidates", "--run", run, "--to-km", "64")

    assert code == EXIT_OK
    data = envelope["data"]
    assert Path(data["path"]).name == "ranking-v1.json"
    sights = next(t for t in data["topics"] if t["worker"] == "research-sights")
    assert [p["ref"] for p in sights["top"]] == ["node/11", "node/12"]
    assert sights["cut"] == {"minor_kind": 1, "unnamed": 1}
    assert [p["ref"] for p in data["pass_by"]] == ["node/14"]
    row = open_run(run).latest_document("ranking")
    assert row["derived_from"] == ["places/places-001.json"]


def test_a_research_plan_with_no_ranking_in_the_run_is_refused(capsys, tmp_path):
    run = _run_with_places(capsys, tmp_path)

    code, envelope = _save_plan(capsys, tmp_path, run, _plan(11))

    assert code == EXIT_CHECKS_FAILED
    assert "research_plan_without_ranking" in _issue_codes(envelope)


def test_the_plan_names_its_ranking_and_a_departure_without_a_note_is_reported(capsys, tmp_path):
    run = _run_with_places(capsys, tmp_path)
    _run(capsys, "rank-candidates", "--run", run, "--to-km", "64")

    code, envelope = _save_plan(capsys, tmp_path, run, _plan(11, 13))

    assert code == EXIT_OK
    assert envelope["data"]["ranking"] == "places/ranking-v1.json"
    assert "research_departure_unexplained" in _issue_codes(envelope)
    plan = json.loads(Path(envelope["data"]["path"]).read_text("utf-8"))
    assert plan["ranking_version"] == 1
    assert [c["rank"] for c in plan["topics"][0]["candidates"]] == [1, None]


def test_prefetch_saves_each_response_and_a_source_and_reports_its_cost(
    capsys, tmp_path, offline_fetch
):
    run = _run_with_places(capsys, tmp_path)
    _run(capsys, "rank-candidates", "--run", run, "--to-km", "64")

    code, envelope = _run(capsys, "prefetch-references", "--run", run)

    assert code == EXIT_OK
    data = envelope["data"]
    assert (data["made"], data["failed"], data["lang"]) == (1, 0, "pl")
    assert data["fetched"][0]["first_line"] == "Zamek is a ruined castle."
    document = json.loads(Path(data["path"]).read_text("utf-8"))
    assert document["sources"][0]["tier"] == "crowd_sourced"
    assert document["sources"][0]["candidate_refs"] == ["node/11"]
    assert (Path(run) / document["fetched"][0]["raw"]).exists()
    assert offline_fetch == ["https://pl.wikipedia.org/api/rest_v1/page/summary/Zamek"]


def _briefed_run(capsys, tmp_path, *extra) -> tuple[str, dict]:
    run = _run_with_places(capsys, tmp_path)
    _run(capsys, "rank-candidates", "--run", run, "--to-km", "64")
    _run(capsys, "prefetch-references", "--run", run)
    code, envelope = _save_plan(capsys, tmp_path, run, _plan(11, 12), *extra)
    assert code == EXIT_OK, envelope
    return run, envelope


def test_save_research_plan_emits_one_brief_per_delegated_topic(capsys, tmp_path, offline_fetch):
    run, envelope = _briefed_run(capsys, tmp_path)

    briefs = envelope["data"]["briefs"]
    assert [b["worker"] for b in briefs] == ["research-sights"]
    brief = WorkerBrief.model_validate_json(Path(briefs[0]["path"]).read_text("utf-8"))
    assert brief.research_plan_version == 1
    assert brief.prefetch == "used"
    assert [c.ref for c in brief.candidates] == ["node/11", "node/12"]
    assert brief.candidates[0].prefetched[0].first_line == "Zamek is a ruined castle."
    assert brief.candidates[0].claims == ["identity", "access"]
    assert not Path(brief.output_path).resolve().is_relative_to(Path(run).resolve())
    assert (Path(run) / "workers/contract/worker-brief.schema.json").exists()
    row = open_run(run).latest_document("brief", "research-sights")
    assert row["derived_from"][:2] == ["workers/research-plan-001.json", "places/ranking-v1.json"]


def test_the_prefetch_switch_off_is_recorded_in_the_brief(capsys, tmp_path, offline_fetch):
    _, envelope = _briefed_run(capsys, tmp_path, "--no-prefetch")

    brief = WorkerBrief.model_validate_json(
        Path(envelope["data"]["briefs"][0]["path"]).read_text("utf-8")
    )
    assert brief.prefetch == "off"
    assert brief.candidates[0].prefetched == []
    assert brief.candidates[0].starting_points == {"wikipedia": "pl:Zamek"}


def _result(**overrides) -> WorkerResult:
    found = ClaimFinding(status="lead", source_ids=["s1"], value="park open")
    defaults = {
        "worker": "research-sights",
        "task": "sights",
        "retrievals_spent": 1,
        "candidates": [
            Candidate(
                name="Pałac",
                osm_type="node",
                osm_id=12,
                claims={"identity": found, "access": found},
            ),
            Candidate(
                name="Zamek",
                osm_type="node",
                osm_id=11,
                claims={
                    "identity": ClaimFinding(
                        status="confirmed", source_ids=["prefetch-1-1"], value="ruined castle"
                    ),
                    "access": ClaimFinding(status="not_found"),
                },
            ),
        ],
        "sources": [Source(id="s1", title="Gmina page", candidate_refs=["node/12"])],
    }
    return WorkerResult(**{**defaults, **overrides})


def _save_result(capsys, tmp_path, run, result: WorkerResult):
    path = tmp_path / "result.json"
    path.write_text(result.model_dump_json(), encoding="utf-8")
    return _run(capsys, "save-worker-result", str(path), "--run", run)


def test_a_result_is_checked_against_its_brief_and_the_prefetch_meets_the_floor(
    capsys, tmp_path, offline_fetch
):
    run, _ = _briefed_run(capsys, tmp_path)

    code, envelope = _save_result(capsys, tmp_path, run, _result())

    assert code == EXIT_OK, envelope
    codes = _issue_codes(envelope)
    # Zamek's one is its prefetched summary, so zero worker retrievals is no gap.
    assert "worker_candidate_below_floor" not in codes
    assert envelope["data"]["brief"] == "workers/brief-research-sights-v1.json"
    # The prefetched record is carried in, as the discovery register's is.
    assert "prefetch-1-1" in envelope["data"]["carried_sources"]
    saved = json.loads(Path(envelope["data"]["path"]).read_text("utf-8"))
    assert saved["brief"] == "workers/brief-research-sights-v1.json"


def test_a_claim_the_brief_did_not_ask_for_is_refused(capsys, tmp_path, offline_fetch):
    run, _ = _briefed_run(capsys, tmp_path)
    result = _result()
    extra = result.candidates[0].model_copy(
        update={
            "claims": {
                **result.candidates[0].claims,
                "hours": ClaimFinding(status="not_found"),
            }
        }
    )
    result = result.model_copy(update={"candidates": [extra, result.candidates[1]]})

    code, envelope = _save_result(capsys, tmp_path, run, result)

    assert code == EXIT_CHECKS_FAILED
    assert "worker_claim_not_asked" in _issue_codes(envelope)


def test_a_result_naming_another_brief_is_refused(capsys, tmp_path, offline_fetch):
    run, _ = _briefed_run(capsys, tmp_path)

    code, envelope = _save_result(
        capsys, tmp_path, run, _result(brief="workers/brief-research-sights-v9.json")
    )

    assert code == EXIT_CHECKS_FAILED
    assert "worker_brief_mismatch" in _issue_codes(envelope)


def test_a_prefetched_record_is_no_workers_spend_in_the_merge(capsys, tmp_path, offline_fetch):
    run, _ = _briefed_run(capsys, tmp_path)
    _save_result(capsys, tmp_path, run, _result())

    code, envelope = _run(capsys, "merge-research", "--run", run)

    assert code == EXIT_OK, envelope
    sights = next(r for r in envelope["data"]["spend"] if r["worker"] == "research-sights")
    spend = sights["per_candidate"]
    assert {row["candidate_ref"]: row["retrievals"] for row in spend} == {
        "node/11": 0,
        "node/12": 1,
    }


def test_a_prefetch_of_another_ranking_is_not_handed_over(capsys, tmp_path, offline_fetch):
    run = _run_with_places(capsys, tmp_path)
    _run(capsys, "rank-candidates", "--run", run, "--to-km", "64")
    _run(capsys, "prefetch-references", "--run", run)
    # Re-ranked after the prefetch: the summaries are of the first ranking.
    _run(capsys, "rank-candidates", "--run", run, "--to-km", "64")

    code, envelope = _save_plan(capsys, tmp_path, run, _plan(11, 12))

    assert code == EXIT_OK
    assert "research_prefetch_other_ranking" in _issue_codes(envelope)
    assert envelope["data"]["briefs"][0]["prefetch"] == "other_ranking"
    assert envelope["data"]["briefs"][0]["prefetched"] == 0
