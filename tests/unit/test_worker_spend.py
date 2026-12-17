"""A worker's spend per candidate, its floor and its cap."""

from __future__ import annotations

from gpx_to_trip.models.research import (
    Candidate,
    WorkerResult,
)
from gpx_to_trip.models.research_plan import ResearchCandidate, ResearchPlan, ResearchTopic
from gpx_to_trip.models.sources import Source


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
    from gpx_to_trip.worker.spend import floor_issues

    return {issue.code for issue in floor_issues(result, topic)}


def _capped(cap: int, *osm_ids: int) -> ResearchTopic:
    return _topic_of(*osm_ids).model_copy(update={"retrieval_quota": 12, "candidate_cap": cap})


def test_the_spend_per_candidate_is_derived_from_the_records_that_name_it():
    """D-77: one retrieval for two candidates counts for both."""
    from gpx_to_trip.models.research import FailedResearch, NotResearched
    from gpx_to_trip.worker.spend import candidate_spend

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
    from gpx_to_trip.worker.spend import candidate_ref_issues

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


def test_each_days_spend_is_held_to_its_own_cap():
    from gpx_to_trip.worker.spend import spend_report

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
