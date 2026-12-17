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
from gpx_to_trip.worker_review import worker_result_issues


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


def _at(minute: int, *refs: str) -> Source:
    import datetime as dt

    return Source(
        id=f"s{minute}",
        title="page",
        retrieved_at=dt.datetime(2026, 11, 17, 10, minute, tzinfo=dt.UTC),
        candidate_refs=list(refs),
    )


def _codes(result: WorkerResult, topic: ResearchTopic) -> set[str]:
    from gpx_to_trip.worker_review import floor_issues

    return {issue.code for issue in floor_issues(result, topic)}


def _capped(cap: int, *osm_ids: int) -> ResearchTopic:
    return _topic_of(*osm_ids).model_copy(update={"retrieval_quota": 12, "candidate_cap": cap})


def test_the_spend_per_candidate_is_derived_from_the_records_that_name_it():
    """D-77: one retrieval for two candidates counts for both."""
    from gpx_to_trip.models.research import FailedResearch, NotResearched
    from gpx_to_trip.worker_review import candidate_spend

    result = WorkerResult(
        worker="research-sights",
        task="sights",
        sources=[
            Source(id="both", title="Town page", candidate_refs=["node/1", "node/2"]),
            Source(id="fort", title="Fort site", candidate_refs=["node/1"]),
            Source(id="osm-1", title="Discovery register", tier="crowd_sourced"),
            Source(id="loose", title="A page for no one"),
        ],
        failed_research=[
            FailedResearch(what="no hours page", candidate_refs=["node/2"]),
            FailedResearch(what="the contract was missing"),
        ],
        not_researched=[NotResearched(candidate_ref="node/3", reason="quota_spent")],
    )

    spend = candidate_spend(result, _topic_of(1, 2, 3), carried={"osm-1"})

    rows = {row["candidate_ref"]: row for row in spend["per_candidate"]}
    assert rows["node/1"]["retrievals"] == 2
    assert rows["node/2"]["retrievals"] == 2  # the shared page and its own failure
    assert rows["node/3"] == {
        "candidate_ref": "node/3",
        "planned": True,
        "retrievals": 0,
        "sources": [],
        "failed": 0,
        "not_researched": "quota_spent",
    }
    # The carried register record was no one's retrieval.
    assert spend["unattributed"] == {"sources": ["loose"], "failed": 1}


def test_a_ref_naming_no_candidate_is_refused():
    from gpx_to_trip.worker_review import candidate_ref_issues

    result = WorkerResult(
        worker="research-sights",
        task="sights",
        candidates=[Candidate(name="Mill", claims={})],
        sources=[Source(id="s1", title="x", candidate_refs=["node/1", "Mill", "node/9"])],
    )

    (issue,) = candidate_ref_issues(result, _topic_of(1))

    assert issue.severity == "error"
    assert issue.detail["refs"] == ["node/9"]


def test_every_candidate_once_then_deeper_is_clean():
    topic = _capped(4, 1, 2)
    result = _spent(_at(1, "node/1"), _at(2, "node/2"), _at(3, "node/1"))

    assert _codes(result, topic) == set()


def test_a_candidate_at_zero_needs_its_reason():
    from gpx_to_trip.models.research import NotResearched

    topic = _capped(4, 1, 2)
    silent = _spent(_at(1, "node/1"))
    searched = _spent(
        _at(1, "node/1"),
        not_researched=[NotResearched(candidate_ref="node/2", reason="nothing_searchable")],
    )

    assert _codes(silent, topic) == {"worker_candidate_below_floor"}
    assert _codes(searched, topic) == set()


def test_one_place_over_its_cap_is_reported():
    """A recorded run: the fortress took 7 of 12."""
    topic = _capped(2, 1, 2)
    result = _spent(_at(1, "node/1"), _at(2, "node/2"), _at(3, "node/1"), _at(4, "node/1"))

    assert _codes(result, topic) == {"worker_candidate_over_cap"}


def test_the_order_of_retrieved_at_is_not_read():
    """D-77: a worker's times are made up, so only the counts are read."""
    topic = _capped(4, 1, 2)
    late = _spent(_at(1, "node/1"), _at(2, "node/1"), _at(3, "node/2"))

    assert _codes(late, topic) == set()


def test_a_deepened_candidate_beside_one_left_for_the_quota_is_not_breadth_first():
    from gpx_to_trip.models.research import NotResearched

    topic = _capped(4, 1, 2)
    result = _spent(
        Source(id="a", title="p", candidate_refs=["node/1"]),
        Source(id="b", title="p", candidate_refs=["node/1"]),
        not_researched=[NotResearched(candidate_ref="node/2", reason="quota_spent")],
    )

    assert _codes(result, topic) == {"worker_not_breadth_first"}


def test_a_riders_candidate_left_at_zero_is_named_whatever_the_reason():
    """8a run: the rider's meal shop was left at quota_spent."""
    from gpx_to_trip.models.research import NotResearched

    topic = _capped(4, 1, 2)
    rider = topic.candidates[1].model_copy(update={"selected_by": "rider"})
    topic = topic.model_copy(update={"candidates": [topic.candidates[0], rider]})
    result = _spent(
        _at(1, "node/1"),
        not_researched=[NotResearched(candidate_ref="node/2", reason="quota_spent")],
    )

    assert _codes(result, topic) == {"worker_rider_candidate_unresearched"}
    assert _codes(_spent(_at(1, "node/1"), _at(2, "node/2")), topic) == set()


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

    from gpx_to_trip.worker_review import review_worker_result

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
    from gpx_to_trip.worker_review import review_worker_result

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
    from gpx_to_trip.worker_review import allocated_by, results_missing_issue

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
    from gpx_to_trip.worker_review import allocated_by

    topic = _topic_of(1).model_copy(update={"retrieval_quota": 12})
    plans = [
        ResearchPlan(version=v, day=1, from_km=0.0, to_km=10.0, retrieval_cap=40, topics=[topic])
        for v in (1, 2)
    ]

    assert allocated_by(plans, [_spent(research_plan_version=1, **result)]) == allocated


def _standing(named, *briefs, days):
    from unittest.mock import Mock

    from gpx_to_trip.worker_review import standing_brief

    listed = [
        (f"workers/brief-research-sights-v{n}.json", Mock(research_plan_version=plan))
        for n, plan in briefs
    ]
    found = standing_brief(named, listed, days)
    return Path(found[0]).name if found else None


def test_a_brief_stands_while_no_later_plan_for_its_day_briefs_the_worker():
    """A smoke run: sights briefed by plan 1, services by plan 2 while the sights
    worker ran; the sights result was checked against plan 2 and refused (D-79a)."""
    days = {1: 1, 2: 1, 3: 2}
    v1 = "runs/r/workers/brief-research-sights-v1.json"

    assert _standing(v1, (1, 1), days=days) == "brief-research-sights-v1.json"
    # Plan 3 is day 2's: another day's brief replaces nothing.
    assert _standing(v1, (1, 1), (2, 3), days=days) == "brief-research-sights-v1.json"
    # Plan 2 is day 1's again: its brief replaced v1, which the result then fails to name.
    assert _standing(v1, (1, 1), (2, 2), days=days) == "brief-research-sights-v2.json"
    # Naming none of the worker's briefs, the newest.
    assert _standing(None, (1, 1), (2, 3), days=days) == "brief-research-sights-v2.json"
    assert _standing(v1, days=days) is None


def test_each_days_spend_is_held_to_its_own_cap():
    from gpx_to_trip.worker_review import spend_report

    plans = [
        ResearchPlan(
            version=day,
            day=day,
            from_km=0.0,
            to_km=10.0,
            retrieval_cap=12,
            topics=[_topic_of(11)],
        )
        for day in (1, 2)
    ]
    results = [
        _spent(retrievals_spent=spent, research_plan_version=version)
        for version, spent in ((1, 7), (2, 12))
    ]

    _, issues = spend_report(results, plans)

    assert [(i.code, i.detail["day"], i.detail["spent"]) for i in issues] == [
        ("research_cap_reached", 2, 12)
    ]

    # Day 1's unknown total hides nothing about day 2.
    unreported = [_spent(research_plan_version=1), results[1]]
    _, issues = spend_report(unreported, plans)
    assert [i.code for i in issues] == ["research_spend_partly_unreported", "research_cap_reached"]
