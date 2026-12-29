"""Tests for the query over merged research."""

from __future__ import annotations

import datetime as dt

from gpx_to_trip.models.research import (
    CandidateFinding,
    ClaimFinding,
    MergedCandidate,
    MergedCandidates,
    WorkerResult,
)
from gpx_to_trip.models.research_plan import ResearchCandidate, ResearchPlan, ResearchTopic
from gpx_to_trip.models.sources import Source
from gpx_to_trip.research.query import query_research
from gpx_to_trip.worker.spend import spend_report

RIDE_DATE = dt.date(2026, 11, 20)


def _claimed(version: int | None = None, **claims: ClaimFinding) -> CandidateFinding:
    return CandidateFinding(
        worker="research-sights",
        task="sights",
        name_as_returned="Fort",
        research_plan_version=version,
        claims=claims,
    )


def _topic_of(*osm_ids: int) -> ResearchTopic:
    return ResearchTopic(
        name="sights",
        worker="research-sights",
        depth="deep",
        claims=["hours"],
        candidates=[ResearchCandidate(osm_type="node", osm_id=i) for i in osm_ids],
    )


def _spent(*sources: Source, **result) -> WorkerResult:
    return WorkerResult(worker="research-sights", task="sights", sources=list(sources), **result)


def _at(minute: int, *refs: str) -> Source:
    import datetime as dt

    return Source(
        id=f"s{minute}",
        title="page",
        retrieved_at=dt.datetime(2026, 11, 17, 10, minute, tzinfo=dt.UTC),
        candidate_refs=list(refs),
    )


def _merged_two() -> MergedCandidates:
    return MergedCandidates(
        candidates=[
            MergedCandidate(
                osm_type="node",
                osm_id=1,
                name="Twierdza Srebrna Góra",
                claims_on={
                    RIDE_DATE: {
                        "hours": ClaimFinding(status="confirmed", source_ids=["s1"], value="9-17")
                    }
                },
                findings=[
                    _claimed(
                        hours=ClaimFinding(status="confirmed", source_ids=["s1"], value="9-17")
                    )
                ],
            ),
            MergedCandidate(
                osm_type="node",
                osm_id=2,
                name="Pałac",
                claims_on={
                    RIDE_DATE: {
                        "hours": ClaimFinding(status="lead", source_ids=["s2"], value="park")
                    }
                },
                findings=[
                    _claimed(hours=ClaimFinding(status="lead", source_ids=["s2"], value="park"))
                ],
            ),
        ]
    )


def _answered() -> tuple[WorkerResult, list[dict]]:
    from gpx_to_trip.models.research import FailedResearch, NotResearched

    result = _spent(
        _at(1, "node/1"),
        _at(2, "node/1"),
        _at(3, "node/2"),
        failed_research=[FailedResearch(what="Gmina page 404", candidate_refs=["node/2"])],
        not_researched=[NotResearched(candidate_ref="node/3", reason="quota_spent")],
    )
    rows, _ = spend_report(
        [result], [ResearchPlan(day=1, from_km=0.0, to_km=60.0, topics=[_topic_of(1, 2, 3)])]
    )
    return result, rows


def test_a_candidates_research_comes_with_its_spend_and_its_failures():
    result, rows = _answered()

    found = query_research(
        _merged_two(), [result], rows, planned_names={"node/3": "Krzyż"}
    ).to_dict()

    first, second = found["candidates"]
    assert first["claims_on"]["2026-11-20"]["hours"] == {
        "status": "confirmed",
        "value": "9-17",
        "source_ids": ["s1"],
    }
    assert first["retrievals"] == 2
    assert second["retrievals"] == 2  # one source and one failed retrieval
    assert second["failed_research"] == [{"worker": "research-sights", "what": "Gmina page 404"}]
    (left,) = found["unreached"]
    assert left["ref"] == "node/3" and left["name"] == "Krzyż"
    assert left["not_researched"] == [{"worker": "research-sights", "reason": "quota_spent"}]
    assert left["retrievals"] == 0


def test_research_is_found_by_folded_name_and_by_status():
    result, rows = _answered()

    by_name = query_research(_merged_two(), [result], rows, names=["srebrna gora"])
    by_status = query_research(_merged_two(), [result], rows, status="lead")

    assert [c["ref"] for c in by_name.candidates] == ["node/1"]
    assert [c["ref"] for c in by_status.candidates] == ["node/2"]
    assert by_name.unreached == []  # a filtered query lists only what it names


def test_a_candidate_no_worker_was_given_has_unknown_spend():
    found = query_research(_merged_two(), [], [])

    assert {c["retrievals"] for c in found.candidates} == {None}
