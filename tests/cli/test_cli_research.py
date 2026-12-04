"""rank-candidates, prefetch-references, and the brief save-research-plan emits (D-78)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from helpers.cli_helpers import (
    _events,
    _found,
    _issue_codes,
    _run,
    _searched_run,
    _selected,
    _write,
)

from gpx_to_trip import prefetch as prefetch_module
from gpx_to_trip.models import (
    Candidate,
    ClaimFinding,
    RequestRecord,
    RiderPreferences,
    Source,
    TripRequest,
    WorkerBrief,
    WorkerResult,
)
from gpx_to_trip.prefetch import geosearch_url
from gpx_to_trip.recorded import recording, recording_name
from gpx_to_trip.result import EXIT_CHECKS_FAILED, EXIT_INPUT_ERROR, EXIT_OK
from gpx_to_trip.runs import open_run

SUMMARY = json.dumps(
    {"title": "Zamek", "description": "ruined castle", "extract": "Zamek is a ruined castle."}
)
# A geosearch's answer, as the search service gives it (D-80).
GEOSEARCH = json.dumps(
    {"batchcomplete": "", "query": {"geosearch": [{"title": "Zamek w Żmigrodzie", "dist": 32.0}]}},
    ensure_ascii=False,
)


def _run_with_places(capsys, tmp_path) -> str:
    run = _searched_run(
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
    _selected(capsys, tmp_path, run)
    return run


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
        if "list=geosearch" in url:
            return 200, "application/json", GEOSEARCH
        return 200, "application/json", SUMMARY

    monkeypatch.setattr(prefetch_module, "http_get", transport)
    monkeypatch.setattr(prefetch_module, "MIN_INTERVAL_S", 0.0)
    return calls


def test_rank_candidates_writes_a_revision_over_places_with_the_cut_counted(capsys, tmp_path):
    run = _run_with_places(capsys, tmp_path)

    code, envelope = _run(capsys, "rank-candidates", "--run", run)

    assert code == EXIT_OK
    data = envelope["data"]
    assert Path(data["path"]).name == "ranking-v1.json"
    sights = next(t for t in data["topics"] if t["worker"] == "research-sights")
    # The cross ranks: a minor kind in the pass is one the rider asked for (D-84).
    assert [p["ref"] for p in sights["top"]] == ["node/11", "node/13", "node/12"]
    assert sights["cut"] == {"unnamed": 1}
    # Always present, null where unset, so a `*` over the entries reads it (D-94).
    assert all("trigger" in p for t in data["topics"] for p in t["top"])
    assert [p["trigger"] for p in sights["top"]] == [None, None, None]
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
    assert envelope["data"]["ranking"] == "places/ranking-v1.json"
    assert "research_departure_unexplained" in _issue_codes(envelope)
    plan = json.loads(Path(envelope["data"]["path"]).read_text("utf-8"))
    assert plan["ranking_version"] == 1
    assert [c["rank"] for c in plan["topics"][0]["candidates"]] == [1, 3]


def test_prefetch_saves_each_response_and_a_source_and_reports_its_cost(
    capsys, tmp_path, offline_fetch
):
    run = _run_with_places(capsys, tmp_path)
    _run(capsys, "rank-candidates", "--run", run)

    code, envelope = _run(capsys, "prefetch-references", "--run", run)

    assert code == EXIT_OK
    data = envelope["data"]
    # Zamek's summary, and one geosearch the linkless Pałac and Krzyż share:
    # they stand at one coordinate. Neither name is in the article's title.
    assert (data["made"], data["failed"], data["lang"]) == (2, 0, "pl")
    assert data["fetched"][0]["first_line"] == "Zamek is a ruined castle."
    assert [(g["name"], g["outcome"]) for g in data["geosearches"]] == [
        ("Krzyż", "no_match"),
        ("Pałac", "no_match"),
    ]
    document = json.loads(Path(data["path"]).read_text("utf-8"))
    assert document["sources"][0]["tier"] == "crowd_sourced"
    assert document["sources"][0]["candidate_refs"] == ["node/11"]
    assert (Path(run) / document["fetched"][0]["raw"]).exists()
    search = document["geosearches"][0]
    assert search["attempts"][0]["status"] == 200 and (Path(run) / search["raw"]).exists()
    assert search["articles"] == [
        {
            "title": "Zamek w Żmigrodzie",
            "dist_m": 32.0,
            "accepted": False,
            "reason": "no_shared_word",
        }
    ]
    assert offline_fetch[0] == "https://pl.wikipedia.org/api/rest_v1/page/summary/Zamek"
    assert len(offline_fetch) == 2 and "list=geosearch" in offline_fetch[1]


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
    assert brief.candidates[0].claims == ["identity", "access"]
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
    assert brief.example == "workers/contract/worker-result.example.json"
    assert (Path(run) / brief.example).exists()
    keys = list(json.loads(Path(briefs[0]["path"]).read_text("utf-8")))
    assert keys.index("example") < keys.index("contract")
    # Zamek's prefetched summary was its one; the other is owed its first.
    assert brief.first_round == ["node/12"]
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
    _run(capsys, "rank-candidates", "--run", run)
    _run(capsys, "prefetch-references", "--run", run)
    # Re-ranked after the prefetch, differently: the summaries are of the first
    # ranking. An identical re-rank is no new version (D-44).
    _run(capsys, "rank-candidates", "--budget", "test", "--run", run)

    code, envelope = _save_plan(capsys, tmp_path, run, _plan(11, 12))

    assert code == EXIT_OK
    assert "research_prefetch_other_ranking" in _issue_codes(envelope)
    assert envelope["data"]["briefs"][0]["prefetch"] == "other_ranking"
    assert envelope["data"]["briefs"][0]["prefetched"] == 0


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


def test_the_services_rank_the_selected_days_meal_then_each_sole_backup(capsys, tmp_path):
    """Research only where the day turns on a service (D-88)."""
    run, day = _services_run(capsys, tmp_path)
    assert [(s["kind"], s["placement"]["place_ref"]) for s in day["stops"]] == [
        ("rest", "node/23"),
        ("meal", "node/21"),
    ]

    code, envelope = _run(capsys, "rank-candidates", "--run", run)

    assert code == EXIT_OK, envelope
    data = envelope["data"]
    assert data["selection"] == "stages/selection-v1.json"
    services = next(t for t in data["topics"] if t["worker"] == "research-services")
    assert [(p["ref"], p["trigger"]) for p in services["top"]] == [
        ("node/21", "meal"),
        ("node/22", "sole_backup"),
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
    assert text is not None and text.startswith("workers/prefetch/prefetch-text-website-")
    assert (Path(run) / text).read_text("utf-8") == "Sobota 10-16"
    assert brief.first_round == []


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
    (topic,) = envelope["data"]["topics"]
    assert [e["rank"] for e in topic["entries"]] == list(range(2, topic["ranked"] + 1))
    assert envelope["data"]["ranking_read"]["kind"] == "ranking"

    code, envelope = _run(capsys, "query-ranking", "--ref", "node/13", "--run", run)
    sights = next(t for t in envelope["data"]["topics"] if t["worker"] == "research-sights")
    (cross,) = sights["entries"]
    assert cross["standing"] == "ranked" and cross["cut"] is None

    code, envelope = _run(capsys, "query-ranking", "--topic", "research-food", "--run", run)
    assert "unknown_topic" in _issue_codes(envelope)


def test_query_ranking_carries_the_prefetched_first_line_of_its_own_ranking_only(
    capsys, tmp_path, offline_fetch
):
    run = _run_with_places(capsys, tmp_path)
    _run(capsys, "rank-candidates", "--run", run)
    _, envelope = _run(capsys, "query-ranking", "--topic", "research-sights", "--run", run)
    assert envelope["data"]["prefetch"] == "not_run"
    assert "first_line" not in envelope["data"]["topics"][0]["entries"][0]

    _run(capsys, "prefetch-references", "--run", run)
    _, envelope = _run(capsys, "query-ranking", "--topic", "research-sights", "--run", run)

    assert envelope["data"]["prefetch"] == "used"
    lines = {e["ref"]: e["first_line"] for e in envelope["data"]["topics"][0]["entries"]}
    # §4.1's question needs the line beside the name; nothing fetched is None.
    assert lines["node/11"] == "Zamek is a ruined castle."
    assert lines["node/12"] is None

    # Re-ranked after the prefetch, differently: its lines describe another
    # candidate set. An identical re-rank is no new version (D-44).
    _run(capsys, "rank-candidates", "--budget", "test", "--run", run)
    _, envelope = _run(capsys, "query-ranking", "--topic", "research-sights", "--run", run)
    assert envelope["data"]["prefetch"] == "other_ranking"
    assert "first_line" not in envelope["data"]["topics"][0]["entries"][0]


def test_an_identical_re_rank_keeps_the_prefetch(capsys, tmp_path, offline_fetch):
    """D-44: re-ranking to read the ranking again writes nothing, so nothing goes stale."""
    run = _run_with_places(capsys, tmp_path)
    _run(capsys, "rank-candidates", "--run", run)
    _run(capsys, "prefetch-references", "--run", run)

    _, ranked = _run(capsys, "rank-candidates", "--run", run)
    _, envelope = _run(capsys, "query-ranking", "--topic", "research-sights", "--run", run)

    assert ranked["data"]["version"] == 1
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


def test_query_research_without_a_merge_is_refused(capsys, tmp_path, offline_fetch):
    run, _ = _briefed_run(capsys, tmp_path)

    _, envelope = _run(capsys, "query-research", "--run", run)

    assert "research_missing" in _issue_codes(envelope)


# --- D-100: the prefetch answered from recordings -----------------------------------

SUMMARY_URL = "https://pl.wikipedia.org/api/rest_v1/page/summary/Zamek"


@pytest.fixture
def no_network(monkeypatch):
    def refused(*args, **kwargs):
        raise AssertionError("a request was sent")

    monkeypatch.setattr(prefetch_module.urllib.request, "urlopen", refused)
    monkeypatch.setattr(prefetch_module, "MIN_INTERVAL_S", 0.0)


def test_a_prefetch_with_no_recording_is_recording_missing_and_sends_nothing(
    capsys, tmp_path, monkeypatch, no_network
):
    run = _run_with_places(capsys, tmp_path)
    _run(capsys, "rank-candidates", "--run", run)
    monkeypatch.setenv("GPX_TO_TRIP_RECORDINGS", str(tmp_path / "empty"))

    code, envelope = _run(capsys, "prefetch-references", "--run", run)

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"recording_missing"}  # not a failed fetch
    assert open_run(run).latest_document("prefetch") is None


def test_a_recorded_summary_is_served_with_the_time_it_was_fetched(
    capsys, tmp_path, monkeypatch, no_network
):
    """An authored stand-in: no third party's page is kept as a fixture."""
    recordings = tmp_path / "recordings"
    recordings.mkdir()
    attempt = {
        "status": 200,
        "content_type": "application/json",
        "body": SUMMARY,
        "fetched_at": "2026-11-20T10:00:00+00:00",
    }
    (recordings / recording_name("prefetch", SUMMARY_URL)).write_text(
        json.dumps(recording("prefetch", SUMMARY_URL, [attempt], attempt["fetched_at"], "a test"))
    )
    # The linkless sights' one geosearch: refused once, then answered.
    search = geosearch_url("pl", 0.0, 0.0)
    refused = {
        "status": 200,
        "content_type": "application/json",
        "body": json.dumps({"error": {"code": "cirrussearch-too-busy-error", "info": "busy"}}),
        "fetched_at": "2026-11-20T10:00:01+00:00",
    }
    answered = {**refused, "body": GEOSEARCH, "fetched_at": "2026-11-20T10:00:06+00:00"}
    (recordings / recording_name("prefetch", search)).write_text(
        json.dumps(recording("prefetch", search, [refused, answered], "2026-11-20", "a test"))
    )
    run = _run_with_places(capsys, tmp_path)
    _run(capsys, "rank-candidates", "--run", run)
    monkeypatch.setenv("GPX_TO_TRIP_RECORDINGS", str(recordings))

    code, envelope = _run(capsys, "prefetch-references", "--run", run)

    assert code == EXIT_OK, envelope
    assert envelope["data"]["fetched"][0]["first_line"] == "Zamek is a ruined castle."
    document = json.loads(Path(envelope["data"]["path"]).read_text("utf-8"))
    assert document["sources"][0]["retrieved_at"].startswith("2026-11-20T10:00:00")
    attempts = document["geosearches"][0]["attempts"]
    assert [a["error_code"] for a in attempts] == ["cirrussearch-too-busy-error", None]
    assert attempts[1]["at"].startswith("2026-11-20T10:00:06")
    call = [e for e in _events(run) if e.get("command") == "prefetch-references"][-1]
    assert call["replayed"] == str(recordings)
