"""Tests for a worker result's review: spend, floor, references and the brief it answers."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest

from gpx_to_trip.models.research import (
    Candidate,
    CandidateFinding,
    ClaimFinding,
    MergedCandidate,
    WorkerResult,
)
from gpx_to_trip.models.research_plan import ResearchCandidate, ResearchPlan, ResearchTopic
from gpx_to_trip.models.sources import Source
from gpx_to_trip.worker.review import worker_result_issues


def _finding(*source_ids: str) -> CandidateFinding:
    """A finding whose identity claim cites ``source_ids``, none where none are given."""
    claims = (
        {
            "identity": ClaimFinding(
                status="confirmed", value="as found", source_ids=list(source_ids)
            )
        }
        if source_ids
        else {}
    )
    return CandidateFinding(
        worker="research-sights",
        task="sights",
        name_as_returned="Fort",
        source_ids=list(source_ids),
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


def test_worker_result_issues_check_references_and_citations_against_the_run():
    """The run's own pass and register are what a result's references and ids resolve in."""
    result = WorkerResult(
        worker="w",
        task="sights",
        candidates=[
            Candidate(
                name="Fort",
                osm_type="node",
                osm_id=1,
                claims={
                    "hours": ClaimFinding(
                        status="confirmed", source_ids=["osm-food-1"], value="9-17"
                    )
                },
            ),
            Candidate(
                name="Tower",
                osm_type="node",
                osm_id=9,
                claims={
                    "hours": ClaimFinding(status="confirmed", source_ids=["nowhere"], value="9-17")
                },
            ),
        ],
    )
    register = {"osm-food-1": Source(id="osm-food-1", title="OSM", tier="crowd_sourced")}

    codes = {
        issue.code: issue
        for issue in worker_result_issues(
            result, {("node", 1): []}, True, Path("places-001.json"), register
        )
    }

    assert codes["worker_citation_resolved_from_the_run"].detail["source_ids"] == ["osm-food-1"]
    assert codes["worker_source_ids_resolve"].detail["source_ids"] == ["nowhere"]
    assert codes["worker_candidate_not_discovered"].detail["references"] == ["node/9"]


def test_an_unread_pass_makes_every_reference_unverifiable():
    result = WorkerResult(
        worker="w", task="sights", candidates=[Candidate(name="Fort", osm_type="node", osm_id=1)]
    )

    issues = worker_result_issues(result, {}, False, Path("places-001.json"))

    assert "worker_candidate_unverifiable_reference" in {issue.code for issue in issues}


def test_a_reviewed_result_carries_the_tools_figures_and_the_runs_records():
    from datetime import UTC, timedelta

    from gpx_to_trip.worker.review import review_worker_result

    plan = ResearchPlan(
        version=2, day=1, from_km=0.0, to_km=60.0, topics=[_topic_of(1)], created_at=None
    )
    plan = plan.model_copy(update={"created_at": datetime(2026, 11, 1, 9, 0, tzinfo=UTC)})
    result = WorkerResult(
        worker="research-sights",
        task="sights",
        elapsed_since_plan_s=1.0,
        candidates=[
            Candidate(
                name="Fort",
                osm_type="node",
                osm_id=1,
                claims={
                    "hours": ClaimFinding(status="lead", source_ids=["osm-food-1"], value="9-17")
                },
            )
        ],
    )
    register = {"osm-food-1": Source(id="osm-food-1", title="OSM", tier="crowd_sourced")}

    review = review_worker_result(
        result,
        references={("node", 1): []},
        places_read=True,
        places_path=Path("places-001.json"),
        recorded=register,
        register_path=Path("sources-001.json"),
        plan=plan,
        brief=None,
        brief_path=None,
        now=plan.created_at + timedelta(minutes=5),
    )

    assert review.result.elapsed_since_plan_s == 300.0
    assert review.result.research_plan_version == 2
    assert [s.id for s in review.carried] == ["osm-food-1"]
    assert [s.id for s in review.saved.sources] == ["osm-food-1"]
    assert review.topic is plan.topics[0] and not review.refused


def test_a_refused_review_names_the_checks_that_refused_it():
    from gpx_to_trip.worker.review import review_worker_result

    result = WorkerResult(
        worker="w",
        task="t",
        delegated=False,
        candidates=[Candidate(name="Fort", osm_type="node", osm_id=9)],
    )

    review = review_worker_result(
        result,
        references={},
        places_read=True,
        places_path=Path("p"),
        recorded={},
        register_path=None,
        plan=None,
        brief=None,
        brief_path=None,
    )

    assert review.refused
    assert "a candidate names a place this run never discovered" in review.reason
    assert "worker_result_claims_not_delegated" in review.reason


def test_a_merge_is_counted_and_a_missing_result_named():
    from gpx_to_trip.research.merge import merge_counts
    from gpx_to_trip.worker.review import allocated_by, results_missing_issue

    merged = [
        MergedCandidate(osm_type="way", osm_id=5, name="Fort", findings=[_finding("s1")] * 2),
        MergedCandidate(name="Hut", findings=[_finding("s2")]),
    ]

    assert merge_counts(merged) == {
        "candidates": 2,
        "findings": 3,
        "researched_by_two_topics": 1,
        "unpositioned": 1,
    }
    assert [i.code for i in results_missing_issue({"a.json", "b.json"}, 1)] == [
        "research_results_missing"
    ]
    assert results_missing_issue({"a.json"}, 1) == []
    assert allocated_by([]) == 0


@pytest.mark.parametrize(
    ("result", "allocated"),
    [
        ({"retrievals_spent": None}, 12),
        ({"retrievals_spent": 3}, 24),
        ({"retrievals_spent": 0, "delegated": False}, 12),
    ],
)
def test_a_rebrief_gets_back_the_quota_only_of_a_topic_left_unanswered(result, allocated):
    """D-64 by D-71's rule: the second plan of the day briefs the same worker again."""
    from gpx_to_trip.worker.review import allocated_by

    topic = _topic_of(1).model_copy(update={"retrieval_quota": 12})
    plans = [
        ResearchPlan(version=v, day=1, from_km=0.0, to_km=10.0, retrieval_cap=40, topics=[topic])
        for v in (1, 2)
    ]

    assert allocated_by(plans, [_spent(research_plan_version=1, **result)]) == allocated


def _plan(version: int, day: int, *osm_ids: int, worker: str = "research-sights") -> ResearchPlan:
    topic = _topic_of(*osm_ids).model_copy(update={"worker": worker})
    return ResearchPlan(version=version, day=day, from_km=0.0, to_km=10.0, topics=[topic])


def _standing(named, plans, *versions):
    """The brief ``standing_brief`` picks among the sights worker's briefs of ``versions``."""
    from unittest.mock import Mock

    from gpx_to_trip.worker.review import standing_brief

    listed = [
        (
            f"workers/brief-research-sights-v{v}.json",
            Mock(research_plan_version=v, worker="research-sights"),
        )
        for v in versions
    ]
    found = standing_brief(named, listed, plans)
    return Path(found[0]).name if found else None


def test_a_brief_stands_until_a_later_one_of_its_day_lists_its_places_again():
    """D-71. A smoke run: sights briefed by plan 1, services by plan 2 while the sights
    worker ran; the sights result was checked against plan 2 and refused (D-79a)."""
    v1 = "runs/r/workers/brief-research-sights-v1.json"
    services = _plan(2, 1, 9, worker="research-services")
    assert _standing(v1, [_plan(1, 1, 1), services], 1) == "brief-research-sights-v1.json"
    # Another day's brief, even of the same place, replaces nothing.
    assert _standing(v1, [_plan(1, 1, 1), _plan(3, 2, 1)], 1, 3) == "brief-research-sights-v1.json"
    # Plan 2 of day 1 lists place 1 again: it replaced v1, which the result then fails to name.
    assert _standing(v1, [_plan(1, 1, 1), _plan(2, 1, 1, 4)], 1, 2) == (
        "brief-research-sights-v2.json"
    )
    # Replaced in turn: v1 by v2, v2 by v3.
    chain = [_plan(1, 1, 1), _plan(2, 1, 1, 4), _plan(3, 1, 4)]
    assert _standing(v1, chain, 1, 2, 3) == "brief-research-sights-v3.json"
    assert _standing(v1, [], 1) == "brief-research-sights-v1.json"
    assert _standing(v1, []) is None


def test_the_12_23_case_a_later_plan_adding_places_leaves_the_first_brief_standing():
    """A recorded run (12-23): day 1's sights plan 1 on the palace, plan 3 on four
    other places, plan 4 day 2's. Plan 1's result was refused against plan 3, and
    its copy naming no brief was checked against day 2's dates."""
    plans = [
        _plan(1, 1, 1),
        _plan(2, 1, 9, worker="research-services"),
        _plan(3, 1, 2, 3, 4, 5),
        _plan(4, 2, 6, 7),
    ]
    v1 = "workers/brief-research-sights-v1.json"
    assert _standing(v1, plans, 1, 3, 4) == "brief-research-sights-v1.json"
    # Naming none: three stand, so no brief is chosen and the result is refused.
    assert _standing(None, plans, 1, 3, 4) is None
    # Naming none where one stands: that one, the run determining it (D-96).
    assert _standing(None, plans[:1], 1) == "brief-research-sights-v1.json"
    assert _standing(None, [_plan(1, 1, 1), _plan(3, 1, 1, 2)], 1, 3) == (
        "brief-research-sights-v3.json"
    )


def test_a_result_naming_no_brief_while_two_stand_is_refused():
    from gpx_to_trip.worker.review import review_worker_result

    review = review_worker_result(
        _spent(),
        references={},
        places_read=False,
        places_path=None,
        recorded={},
        register_path=None,
        plan=None,
        brief=None,
        brief_path=None,
        unnamed=[
            ("workers/brief-research-sights-v1.json", 1),
            ("workers/brief-research-sights-v4.json", 2),
        ],
    )

    unnamed = [i for i in review.issues if i.code == "worker_brief_unnamed"]
    assert review.refused and [i.severity for i in unnamed] == ["error"]
    assert unnamed[0].detail["briefs"][1] == {
        "path": "workers/brief-research-sights-v4.json",
        "day": 2,
    }
