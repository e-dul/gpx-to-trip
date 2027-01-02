"""rank-candidates, and the brief save-research-plan emits (D-78); prefetch-references is test_cli_prefetch."""

from __future__ import annotations

import json
from pathlib import Path

from helpers.cli_helpers import (
    GEOSEARCH,
    _found,
    _issue,
    _issue_codes,
    _run,
    _run_with_places,
    _searched_run,
    _selected,
    _write,
)

from gpx_to_trip.constants.network import CONTACT_ENVIRONMENT
from gpx_to_trip.constants.research import RESEARCH_BUDGET, ResearchBudget
from gpx_to_trip.models.request import RiderPreferences, TripRequest
from gpx_to_trip.models.request_record import RequestRecord
from gpx_to_trip.models.research import Candidate, ClaimFinding, WorkerBrief, WorkerResult
from gpx_to_trip.models.sources import Source
from gpx_to_trip.prefetch import fetch as prefetch_module
from gpx_to_trip.runs import open_run
from gpx_to_trip.steps import ranking as ranking_step
from gpx_to_trip.types.result import EXIT_CHECKS_FAILED, EXIT_OK


def _rank_differently(capsys, monkeypatch, run: str) -> None:
    """Re-rank on smaller quotas, so the ranking differs and is a new version (D-44)."""
    smaller = ResearchBudget(
        retrieval_cap=RESEARCH_BUDGET.retrieval_cap,
        cap_reason=RESEARCH_BUDGET.cap_reason,
        worker_quotas={"research-sights": 5, "research-services": 2},
    )
    monkeypatch.setattr(ranking_step, "RESEARCH_BUDGET", smaller)
    _run(capsys, "rank-candidates", "--run", run)
    monkeypatch.setattr(ranking_step, "RESEARCH_BUDGET", RESEARCH_BUDGET)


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


def test_rank_candidates_writes_a_revision_over_places_with_the_cut_counted(capsys, tmp_path):
    run = _run_with_places(capsys, tmp_path)

    code, envelope = _run(capsys, "rank-candidates", "--run", run)

    assert code == EXIT_OK
    (data,) = envelope["data"]["days"]
    assert Path(data["path"]).name == "ranking-day-1-v1.json"
    sights = next(t for t in data["topics"] if t["worker"] == "research-sights")
    # The cross ranks: a minor kind in the pass is one the rider asked for (D-84).
    assert [p["ref"] for p in sights["places"]] == ["node/11", "node/13", "node/12"]
    assert sights["cut"] == {"unnamed": 1}
    # Always present, null where unset, so a `*` over the entries reads it (D-94).
    assert all("trigger" in p for t in data["topics"] for p in t["places"])
    assert [p["trigger"] for p in sights["places"]] == [None, None, None]
    assert [p["ref"] for p in data["pass_by"]] == ["node/14"]
    row = open_run(run).latest_document("ranking")
    assert row["derived_from"] == [
        "places/places-001.json",
        "input/request-record-v1.json",
        "stages/selection-v1.json",
    ]


def test_a_research_plan_with_no_ranking_in_the_run_is_refused(capsys, tmp_path):
    run = _run_with_places(capsys, tmp_path)

    code, envelope = _save_plan(capsys, tmp_path, run, _plan(11))

    assert code == EXIT_CHECKS_FAILED
    assert "research_plan_without_ranking" in _issue_codes(envelope)


def test_the_plan_names_its_ranking_and_a_departure_without_a_note_is_reported(capsys, tmp_path):
    run = _run_with_places(capsys, tmp_path)
    _run(capsys, "rank-candidates", "--run", run)

    # The palace, third, ahead of the cross it skipped.
    code, envelope = _save_plan(capsys, tmp_path, run, _plan(11, 12))

    assert code == EXIT_OK
    assert envelope["data"]["ranking"] == "places/ranking-day-1-v1.json"
    assert "research_departure_unexplained" in _issue_codes(envelope)
    plan = json.loads(Path(envelope["data"]["path"]).read_text("utf-8"))
    assert plan["ranking_version"] == 1
    assert [c["rank"] for c in plan["topics"][0]["candidates"]] == [1, 3]


def _briefed_run(capsys, tmp_path, *extra) -> tuple[str, dict]:
    run = _run_with_places(capsys, tmp_path)
    _run(capsys, "rank-candidates", "--run", run)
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
    assert brief.candidates[0].prefetched[0].source_id == "prefetch-1-1"
    # The ref is the join; its two parts, a position and a rank are not repeated (D-94).
    assert not {"osm_type", "osm_id", "lat", "lon", "rank"} & set(
        brief.candidates[0].model_dump(exclude_unset=False)
    )
    # Its own tag reached its article: identity is settled, not asked (D-80, rule 4).
    assert brief.candidates[0].claims == ["access"]
    # The run's inbox, absolute: nothing reads it as a result (D-17).
    assert (
        Path(brief.output_path)
        == (Path(run) / "workers/inbox/research-sights-plan-1.json").resolve()
    )
    # No brief schema: no worker opened one in six (D-79).
    assert not (Path(run) / "workers/contract/worker-brief.schema.json").exists()
    assert (Path(run) / "workers/contract/worker-result.example.json").exists()
    # The example is what the worker writes from, named ahead of the schema: the
    # second 8a run's workers opened the schema the brief named as the contract.
    # Absolute, as output_path is: a worker reads a relative path against the
    # project, where its hook refuses it.
    contract_dir = (Path(run) / "workers/contract").resolve()
    assert brief.example == str(contract_dir / "worker-result.example.json")
    assert brief.contract == str(contract_dir / "worker-result.schema.json")
    assert Path(brief.example).exists() and Path(brief.contract).exists()
    keys = list(json.loads(Path(briefs[0]["path"]).read_text("utf-8")))
    assert keys.index("example") < keys.index("contract")
    # A prefetched page is no turn: every candidate has one in the first round (D-80).
    first = {c.ref for c in brief.candidates}
    assert {item.split()[0] for item in brief.order[: len(first)]} == first
    row = open_run(run).latest_document("brief", "research-sights")
    assert row["derived_from"][:2] == [
        "workers/research-plan-001.json",
        "places/ranking-day-1-v1.json",
    ]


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


def test_a_result_is_checked_against_its_brief_and_the_prefetch_is_no_retrieval(
    capsys, tmp_path, offline_fetch
):
    run, _ = _briefed_run(capsys, tmp_path)

    code, envelope = _save_result(capsys, tmp_path, run, _result())

    assert code == EXIT_OK, envelope
    # Zamek's summary took identity off its list and is no retrieval: its access
    # was still owed one, and none was spent (D-80, D-77).
    assert _issue(envelope, "worker_candidate_below_floor")["detail"]["candidates"] == ["node/11"]
    assert envelope["data"]["brief"] == "workers/brief-research-sights-v1.json"
    # The prefetched record is carried in, as the discovery register's is.
    assert "prefetch-1-1" in envelope["data"]["carried_sources"]
    saved = json.loads(Path(envelope["data"]["path"]).read_text("utf-8"))
    assert saved["brief"] == "workers/brief-research-sights-v1.json"


def test_a_claim_the_brief_did_not_ask_for_is_saved_with_a_warning(capsys, tmp_path, offline_fetch):
    """Bought outside the plan, and kept: the merge already contradicts a disagreement (D-96)."""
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

    assert code == EXIT_OK
    assert _issue(envelope, "worker_claim_not_asked")["severity"] == "warning"


def test_a_result_naming_another_brief_is_refused(capsys, tmp_path, offline_fetch):
    run, _ = _briefed_run(capsys, tmp_path)

    code, envelope = _save_result(
        capsys, tmp_path, run, _result(brief="workers/brief-research-sights-v9.json")
    )

    assert code == EXIT_CHECKS_FAILED
    assert "worker_brief_mismatch" in _issue_codes(envelope)


def test_a_candidate_the_brief_did_not_name_is_saved_as_an_addition(
    capsys, tmp_path, offline_fetch
):
    """Kept, with a warning: whether to use it is the planner's call."""
    run, _ = _briefed_run(capsys, tmp_path)
    result = _result()
    # The cross the ranking listed third, outside the brief's two.
    found = ClaimFinding(status="lead", source_ids=["s1"], value="a wayside cross")
    added = Candidate(
        name="Krzyż", osm_type="node", osm_id=13, claims={"identity": found, "access": found}
    )
    result = result.model_copy(update={"candidates": [*result.candidates, added]})

    code, envelope = _save_result(capsys, tmp_path, run, result)

    assert code == EXIT_OK, envelope
    issue = _issue(envelope, "worker_candidate_not_in_brief")
    assert issue["severity"] == "warning"
    assert issue["detail"] == {"candidates": ["node/13"], "total": 1}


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


def test_a_re_rank_reaches_the_brief_with_its_pages_carried_not_fetched_again(
    capsys, tmp_path, offline_fetch, monkeypatch
):
    run = _run_with_places(capsys, tmp_path)
    _run(capsys, "rank-candidates", "--run", run)
    _run(capsys, "prefetch-references", "--run", run)
    fetched_before = len(offline_fetch)
    # Re-ranked after the prefetch, differently. An identical re-rank is no new
    # version (D-44).
    _rank_differently(capsys, monkeypatch, run)

    code, envelope = _save_plan(capsys, tmp_path, run, _plan(11, 12))

    assert code == EXIT_OK
    # The plan's top-up carried the page the first call fetched (D-80, rule 2).
    (brief,) = envelope["data"]["briefs"]
    assert brief["prefetch"] == "used" and brief["prefetched"] == 1
    top_up = envelope["data"]["prefetch"]
    assert top_up["carried"] == 1 and top_up["made"] == len(offline_fetch) - fetched_before
    assert not any("summary/Zamek" in url for url in offline_fetch[fetched_before:])
    document = json.loads(Path(top_up["path"]).read_text("utf-8"))
    (carried,) = [e for e in document["fetched"] if e["carried_from"]]
    assert carried["candidate_ref"] == "node/11" and carried["source_id"] == "prefetch-1-1"
    assert document["research_plan"].endswith("research-plan-001.json")


def test_a_failed_fetch_is_not_carried_and_the_top_up_tries_it_again(capsys, tmp_path, monkeypatch):
    calls: list[str] = []

    def failing(url, timeout):
        calls.append(url)
        if "list=geosearch" in url:
            return 200, "application/json", GEOSEARCH
        raise OSError("timed out")

    monkeypatch.setattr(prefetch_module, "http_get", failing)
    monkeypatch.setattr(prefetch_module, "MIN_INTERVAL_S", 0.0)
    run = _run_with_places(capsys, tmp_path)
    _run(capsys, "rank-candidates", "--run", run)
    _run(capsys, "prefetch-references", "--run", run)

    _, envelope = _save_plan(capsys, tmp_path, run, _plan(11, 12))

    summary = "https://pl.wikipedia.org/api/rest_v1/page/summary/Zamek"
    assert calls.count(summary) == 2
    assert "prefetch_failed" in _issue_codes(envelope)
    assert envelope["data"]["briefs"][0]["prefetched"] == 0


def test_no_prefetch_switches_the_top_up_off_too(capsys, tmp_path, offline_fetch):
    run = _run_with_places(capsys, tmp_path)
    _run(capsys, "rank-candidates", "--run", run)

    code, envelope = _save_plan(capsys, tmp_path, run, _plan(11, 12), "--no-prefetch")

    assert code == EXIT_OK and offline_fetch == []
    assert envelope["data"]["prefetch"] is None
    assert envelope["data"]["briefs"][0]["prefetch"] == "off"


def test_a_session_with_the_prefetch_off_has_no_top_up(
    capsys, tmp_path, monkeypatch, offline_fetch
):
    run = _run_with_places(capsys, tmp_path)
    _run(capsys, "rank-candidates", "--run", run)
    monkeypatch.setenv("GPX_TO_TRIP_PREFETCH", "off")

    code, envelope = _save_plan(capsys, tmp_path, run, _plan(11, 12))

    assert code == EXIT_OK and offline_fetch == []
    assert envelope["data"]["briefs"][0]["prefetch"] == "off"


def _services_run(capsys, tmp_path) -> tuple[str, dict]:
    """A selected day: a rest on the bench at km 20, the meal at the restaurant at km 40.

    Its backups: km 0-20 holds one shop, km 20-40 and km 40-65 none.
    """
    run = _searched_run(
        capsys,
        tmp_path,
        None,
        [
            _found("Bar", 40.0, category="food", osm_id=21, tags={"amenity": "restaurant"}),
            _found("Sklep", 10.0, category="supplies", osm_id=22, tags={"shop": "convenience"}),
            _found("Ławka", 20.0, category="rest", osm_id=23, tags={"leisure": "picnic_table"}),
        ],
        {"food": 300.0, "supplies": 300.0, "rest": 300.0},
    )
    return run, _selected(capsys, tmp_path, run)


def test_a_stop_that_took_a_place_carries_what_it_is(capsys, tmp_path):
    """D-88: read before the ref is stripped, so a stop row can say it."""
    _, day = _services_run(capsys, tmp_path)

    assert [(s["name"], s["what"]) for s in day["stops"]] == [
        ("Ławka", "leisure=picnic_table"),
        ("Bar", "amenity=restaurant"),
    ]


def test_the_services_rank_each_sole_backup_and_the_meal_triggers_nothing(capsys, tmp_path):
    """Research only where the day turns on a service (D-88): the meal's place
    is the rider's pick at §4.1, so the ranking researches none unasked."""
    run, day = _services_run(capsys, tmp_path)
    assert [(s["kind"], s["placement"]["place_ref"]) for s in day["stops"]] == [
        ("rest", "node/23"),
        ("meal", "node/21"),
    ]

    code, envelope = _run(capsys, "rank-candidates", "--run", run)

    assert code == EXIT_OK, envelope
    (data,) = envelope["data"]["days"]
    assert data["selection"] == "stages/selection-v1.json"
    services = next(t for t in data["topics"] if t["worker"] == "research-services")
    assert [(p["ref"], p["trigger"]) for p in services["places"]] == [
        ("node/22", "sole_backup"),
        ("node/21", "spread"),
    ]
    assert services["thin_stretches"] == [
        {"from_km": 0.0, "to_km": 20.0, "found": 1},
        {"from_km": 20.0, "to_km": 40.0, "found": 0},
        {"from_km": 40.0, "to_km": 65.0, "found": 0},
    ]
    found = next(i for i in envelope["issues"] if i["code"] == "stretch_without_backups")
    assert [(s["from_km"], s["to_km"]) for s in found["detail"]["stretches"]] == [
        (20.0, 40.0),
        (40.0, 65.0),
    ]


def test_rank_candidates_without_a_selection_is_refused(capsys, tmp_path):
    """The services are triggered from the selected day, which exists once one is chosen."""
    run = _searched_run(capsys, tmp_path, None, [_found("Sklep", 30.0)], {"food": 300.0})

    code, envelope = _run(capsys, "rank-candidates", "--run", run)

    assert code != EXIT_OK
    assert "ranking_without_selection" in _issue_codes(envelope)
    assert open_run(run).latest_document("ranking") is None


def test_a_day_the_selection_does_not_hold_is_refused(capsys, tmp_path):
    run, _ = _services_run(capsys, tmp_path)

    code, envelope = _run(capsys, "rank-candidates", "--run", run, "--day", "2")

    assert code != EXIT_OK
    assert "ranking_day_not_selected" in _issue_codes(envelope)


def test_query_places_rolls_the_route_bins_into_service_stretches(capsys, tmp_path):
    """The rider's checkpoint sees where a shop is and where none is (D-67)."""
    run = _run_with_places(capsys, tmp_path)
    opened = open_run(run)
    rows = [
        {"from_km": float(km), "to_km": float(km + 1), "counts": {"food": 1 if km < 3 else 0}}
        for km in range(40)
    ]
    opened.write_document(
        "route-bins",
        {"bin_km": 1.0, "bins": rows},
        directory="places",
        derived_from=[opened.latest_document("places")["path"]],
    )
    trip = TripRequest(
        title="T",
        track="t.gpx",
        default_start_time="09:00",
        preferences=RiderPreferences(resupply_every={"every": {"km": 25}}),
    )
    opened.write_revision(
        "request-record",
        RequestRecord(request=trip, source="test").model_dump(mode="json"),
        directory="input",
    )

    code, envelope = _run(capsys, "query-places", "--stretches", "--category", "food", "--run", run)

    assert code == EXIT_OK
    data = envelope["data"]
    assert [(s["from_km"], s["to_km"], s["served"]) for s in data["stretches"]] == [
        (0.0, 3.0, True),
        (3.0, 40.0, False),
    ]
    assert data["resupply_every_km"] == 25
    assert "km 0-3: 3 food" in envelope["message"]
    assert "stretch_longer_than_resupply_every" in _issue_codes(envelope)


def test_query_places_stretches_without_route_bins_is_an_input_error(capsys, tmp_path):
    run = _searched_run(capsys, tmp_path, None, [_found("Sklep", 30.0)], {"food": 300.0})

    code, envelope = _run(capsys, "query-places", "--stretches", "--run", run)

    assert code != EXIT_OK
    assert "route_bins_missing" in _issue_codes(envelope)


def test_a_prefetched_website_reaches_the_brief_as_its_readable_text(capsys, tmp_path, monkeypatch):
    """The 8a run's services worker re-fetched a page the prefetch held (D-80)."""
    page = "<html><head><script>x()</script></head><body><p>Sobota 10-16</p></body></html>"
    empty = json.dumps({"query": {"geosearch": []}})

    def transport(url, timeout):
        if "list=geosearch" in url:
            return 200, "application/json", empty
        return 200, "text/html", page

    monkeypatch.setattr(prefetch_module, "http_get", transport)
    monkeypatch.setattr(prefetch_module, "MIN_INTERVAL_S", 0.0)
    run = _searched_run(
        capsys,
        tmp_path,
        None,
        [
            _found(
                "Pałac",
                40.0,
                category="attraction",
                osm_id=12,
                tags={"historic": "manor", "website": "https://palac.example"},
            )
        ],
        {"attraction": 2500.0},
    )
    _selected(capsys, tmp_path, run)
    _run(capsys, "rank-candidates", "--run", run)
    _run(capsys, "prefetch-references", "--run", run)

    code, envelope = _save_plan(capsys, tmp_path, run, _plan(12))

    assert code == EXIT_OK, envelope
    brief = WorkerBrief.model_validate_json(
        Path(envelope["data"]["briefs"][0]["path"]).read_text("utf-8")
    )
    text = brief.candidates[0].prefetched[0].text
    prefetch_dir = (Path(run) / "workers/prefetch").resolve()
    assert text is not None and text.startswith(f"{prefetch_dir}/prefetch-text-website-")
    assert (Path(run) / text).read_text("utf-8") == "Sobota 10-16"
    assert brief.order[0].startswith(brief.candidates[0].ref)


def test_a_page_two_candidates_share_is_one_file_named_for_the_fetch(capsys, tmp_path, monkeypatch):
    """A recorded run: a chain's page filed under one store read as a wrong mapping."""
    page = "<html><body><p>Pn-Sb 06:00-22:30</p></body></html>"
    calls: list[str] = []

    def transport(url, timeout):
        calls.append(url)
        return 200, "text/html", page

    monkeypatch.setattr(prefetch_module, "http_get", transport)
    monkeypatch.setattr(prefetch_module, "MIN_INTERVAL_S", 0.0)
    chain = {"shop": "supermarket", "website": "https://chain.example"}
    run = _searched_run(
        capsys,
        tmp_path,
        None,
        [
            _found("Dino", 10.0, category="food", osm_id=31, tags=chain),
            _found("Dino", 50.0, category="food", osm_id=32, tags=chain),
        ],
        {"food": 300.0},
    )
    _selected(capsys, tmp_path, run)
    _run(capsys, "rank-candidates", "--run", run)

    code, envelope = _run(capsys, "prefetch-references", "--run", run)

    assert code == EXIT_OK, envelope
    assert calls == ["https://chain.example"]
    entries = envelope["data"]["fetched"]
    assert {e["candidate_ref"] for e in entries} == {"node/31", "node/32"}
    texts = {e["text"] for e in json.loads(Path(envelope["data"]["path"]).read_text())["fetched"]}
    assert len(texts) == 1
    (text,) = texts
    assert text.startswith("workers/prefetch/prefetch-text-website-1-1-")
    assert "node" not in text


def test_an_unnamed_candidate_in_the_plan_is_reported_before_the_spend(capsys, tmp_path):
    """A recorded run: two unnamed viewpoints reached the brief as the rider's."""
    run = _run_with_places(capsys, tmp_path)
    _run(capsys, "rank-candidates", "--run", run)
    document = _plan(11)
    document["topics"][0]["candidates"].append(
        {"osm_type": "node", "osm_id": 14, "selected_by": "rider"}
    )

    code, envelope = _save_plan(capsys, tmp_path, run, document)

    assert code == EXIT_OK, envelope
    issue = next(i for i in envelope["issues"] if i["code"] == "research_candidate_unsearchable")
    assert issue["severity"] == "warning"
    assert issue["detail"]["candidates"] == [
        {"topic": "sights", "candidate_ref": "node/14", "selected_by": "rider"}
    ]


def test_a_named_candidate_raises_no_unsearchable_warning(capsys, tmp_path):
    run = _run_with_places(capsys, tmp_path)
    _run(capsys, "rank-candidates", "--run", run)

    _, envelope = _save_plan(capsys, tmp_path, run, _plan(11, 12))

    assert "research_candidate_unsearchable" not in _issue_codes(envelope)


# --- the stored ranking and research, queried (D-94) -------------------------


def test_query_ranking_pages_the_order_and_refuses_an_unknown_topic(
    capsys, tmp_path, offline_fetch
):
    run = _run_with_places(capsys, tmp_path)
    _run(capsys, "rank-candidates", "--run", run)

    code, envelope = _run(
        capsys, "query-ranking", "--topic", "research-sights", "--from-rank", "2", "--run", run
    )

    assert code == EXIT_OK, envelope
    (topic,) = envelope["data"]["days"][0]["topics"]
    assert [e["rank"] for e in topic["places"]] == list(range(2, topic["counts"]["ranked"] + 1))
    assert envelope["data"]["days"][0]["ranking_read"]["kind"] == "ranking"

    code, envelope = _run(capsys, "query-ranking", "--ref", "node/13", "--run", run)
    sights = next(
        t for t in envelope["data"]["days"][0]["topics"] if t["worker"] == "research-sights"
    )
    (cross,) = sights["places"]
    assert cross["standing"] == "ranked" and cross["cut"] is None

    code, envelope = _run(capsys, "query-ranking", "--topic", "research-food", "--run", run)
    assert "unknown_topic" in _issue_codes(envelope)


def test_query_ranking_carries_each_places_prefetched_first_line(
    capsys, tmp_path, offline_fetch, monkeypatch
):
    run = _run_with_places(capsys, tmp_path)
    _run(capsys, "rank-candidates", "--run", run)
    _, envelope = _run(capsys, "query-ranking", "--topic", "research-sights", "--run", run)
    assert envelope["data"]["prefetch"] == "not_run"
    assert "first_line" not in envelope["data"]["days"][0]["topics"][0]["places"][0]

    _run(capsys, "prefetch-references", "--run", run)
    _, envelope = _run(capsys, "query-ranking", "--topic", "research-sights", "--run", run)

    assert envelope["data"]["prefetch"] == "used"
    lines = {e["ref"]: e["first_line"] for e in envelope["data"]["days"][0]["topics"][0]["places"]}
    # §4.1's question needs the line beside the name; nothing fetched is None.
    assert lines["node/11"] == "Zamek is a ruined castle."
    assert lines["node/12"] is None

    # Re-ranked after the prefetch, differently: a line is the place's own
    # page's, whichever call fetched it (D-80, rule 2).
    _rank_differently(capsys, monkeypatch, run)
    _, envelope = _run(capsys, "query-ranking", "--topic", "research-sights", "--run", run)
    assert envelope["data"]["prefetch"] == "used"
    lines = {e["ref"]: e["first_line"] for e in envelope["data"]["days"][0]["topics"][0]["places"]}
    assert lines["node/11"] == "Zamek is a ruined castle."


def test_query_ranking_carries_the_first_line_beside_a_pick(capsys, tmp_path, offline_fetch):
    """D-78: an alternative and a cluster's places are shown with their pages' lines."""
    run = _run_with_places(capsys, tmp_path)
    _, ranked = _run(capsys, "rank-candidates", "--run", run)
    _run(capsys, "prefetch-references", "--run", run)
    # The fixture is too small to hold a span past its picks: name the
    # fetched castle as another pick's alternative in the stored ranking.
    path = Path(ranked["data"]["days"][0]["path"])
    document = json.loads(path.read_text(encoding="utf-8"))
    sights = next(t for t in document["topics"] if t["worker"] == "research-sights")
    other = next(p for p in sights["places"] if p["ref"] == "node/12")
    other["alternative"] = "node/11"
    path.write_text(json.dumps(document), encoding="utf-8")

    _, envelope = _run(capsys, "query-ranking", "--ref", "node/12", "--run", run)

    sights = next(
        t for t in envelope["data"]["days"][0]["topics"] if t["worker"] == "research-sights"
    )
    (entry,) = sights["places"]
    assert entry["alternative"]["ref"] == "node/11"
    assert entry["alternative"]["first_line"] == "Zamek is a ruined castle."


def test_an_identical_re_rank_keeps_the_prefetch(capsys, tmp_path, offline_fetch):
    """D-44: re-ranking to read the ranking again writes nothing, so nothing goes stale."""
    run = _run_with_places(capsys, tmp_path)
    _run(capsys, "rank-candidates", "--run", run)
    _run(capsys, "prefetch-references", "--run", run)

    _, ranked = _run(capsys, "rank-candidates", "--run", run)
    _, envelope = _run(capsys, "query-ranking", "--topic", "research-sights", "--run", run)

    assert ranked["data"]["days"][0]["version"] == 1
    assert "revision_unchanged" in _issue_codes(ranked)
    assert envelope["data"]["prefetch"] == "used"


def test_query_ranking_without_a_ranking_is_refused(capsys, tmp_path):
    run = _run_with_places(capsys, tmp_path)

    _, envelope = _run(capsys, "query-ranking", "--run", run)

    assert "ranking_missing" in _issue_codes(envelope)


def test_query_research_lists_claims_and_spend_per_candidate(capsys, tmp_path, offline_fetch):
    run, _ = _briefed_run(capsys, tmp_path)
    _save_result(capsys, tmp_path, run, _result())
    _run(capsys, "merge-research", "--run", run)

    code, envelope = _run(capsys, "query-research", "--name", "zamek", "--run", run)

    assert code == EXIT_OK, envelope
    (zamek,) = envelope["data"]["candidates"]
    assert zamek["ref"] == "node/11"
    assert zamek["claims"]["identity"]["status"] == "confirmed"
    # The prefetched page was no worker's retrieval, as merge-research counts it.
    assert zamek["retrievals"] == 0

    _, envelope = _run(capsys, "query-research", "--status", "lead", "--run", run)
    assert [c["ref"] for c in envelope["data"]["candidates"]] == ["node/12"]

    # Several names, a candidate matching any.
    _, envelope = _run(capsys, "query-research", "--name", "zamek", "--name", "PAŁAC", "--run", run)
    assert [c["ref"] for c in envelope["data"]["candidates"]] == ["node/11", "node/12"]


def test_query_research_without_a_merge_is_refused(capsys, tmp_path, offline_fetch):
    run, _ = _briefed_run(capsys, tmp_path)

    _, envelope = _run(capsys, "query-research", "--run", run)

    assert "research_missing" in _issue_codes(envelope)


def test_a_runs_prefetches_warn_of_a_missing_contact_once(
    capsys, tmp_path, monkeypatch, offline_fetch
):
    monkeypatch.delenv(CONTACT_ENVIRONMENT, raising=False)
    run = _run_with_places(capsys, tmp_path)
    _run(capsys, "rank-candidates", "--run", run)
    _, first = _run(capsys, "prefetch-references", "--run", run)
    _, second = _save_plan(capsys, tmp_path, run, _plan(11, 12))

    assert offline_fetch
    assert "contact_missing" in _issue_codes(first)
    assert "contact_missing" not in _issue_codes(second)
