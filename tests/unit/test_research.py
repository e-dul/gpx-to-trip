"""The pure parts of `research`: the claim vocabulary and its merge, joins on
OSM reference, and what counts as researched.

The §5 funnel itself -- budget, review, merge -- is tested through the CLI in
`tests/cli/test_cli_plan.py`.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest
from helpers.place_helpers import _place
from pydantic import ValidationError

from gpx_to_trip.models import (
    CLAIMS,
    Candidate,
    CandidateFinding,
    Claim,
    ClaimFinding,
    MergedCandidate,
    MergedCandidates,
    ResearchCandidate,
    ResearchPlan,
    ResearchTopic,
    Source,
    WorkerResult,
)
from gpx_to_trip.research import (
    Researched,
    claim_issues,
    merge_claims,
    not_delegated_result,
    place_reference,
    query_research,
    researched,
    spend_report,
    topic_for,
    unanswered_topics,
    unknown_references,
    worker_result_issues,
)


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


def _claimed(version: int | None = None, **claims: ClaimFinding) -> CandidateFinding:
    return CandidateFinding(
        worker="research-sights",
        task="sights",
        name_as_returned="Fort",
        research_plan_version=version,
        claims=claims,
    )


def test_every_claim_names_its_step_and_its_bar():
    assert set(CLAIMS) == set(Claim.__args__)
    assert CLAIMS["identity"].asked_by == "prefetch"
    assert CLAIMS["hours"].asked_by == "research"
    assert CLAIMS["hours"].confirmed_by == {"official"}  # D-29


def test_a_topic_claims_from_the_vocabulary_only():
    with pytest.raises(ValidationError):
        ResearchTopic(name="s", worker="w", depth="deep", claims=["open on the ride date"])
    with pytest.raises(ValidationError):
        ResearchTopic(name="s", worker="w", depth="deep", claims=["hours", "hours"])


@pytest.mark.parametrize(
    "claim",
    [
        {"status": "confirmed", "source_ids": [], "value": "open"},  # nothing it rests on
        {"status": "lead", "source_ids": ["s1"]},  # says nothing it found
        {"status": "not_applicable", "source_ids": []},
    ],
)
def test_a_claim_that_asserts_cites_its_grounds(claim):
    with pytest.raises(ValidationError):
        ClaimFinding.model_validate(claim)


def test_not_found_needs_no_source():
    assert ClaimFinding(status="not_found").source_ids == []


@pytest.mark.parametrize(
    ("claim", "value"),
    [("visit_minutes", "about an hour"), ("visit_forms", "seen from outside"), ("hours", 30)],
)
def test_a_claim_value_has_the_claims_shape(claim, value):
    found = {"status": "confirmed", "source_ids": ["s1"], "value": value}
    with pytest.raises(ValidationError):
        Candidate.model_validate({"name": "Fort", "claims": {claim: found}})


def test_the_sample_castle_validates_and_cites_every_claims_source():
    """D-76: a status per claim, the castle from a recorded run."""
    candidate = Candidate.model_validate(
        {
            "name": "Zamek",
            "osm_type": "way",
            "osm_id": 1358292982,
            "claims": {
                "identity": {"status": "confirmed", "source_ids": ["wiki-1"], "value": "ruin"},
                "access": {"status": "lead", "source_ids": ["gmina-1"], "value": "park open"},
                "visit_forms": {
                    "status": "confirmed",
                    "source_ids": ["gmina-1"],
                    "value": ["seen from outside", "walk in the park"],
                },
                "hours": {"status": "not_applicable", "source_ids": ["gmina-1"]},
                "visit_minutes": {"status": "not_found", "source_ids": []},
            },
        }
    )
    assert candidate.cited() == ["wiki-1", "gmina-1"]


def test_an_unanswered_claim_reads_as_unasked():
    merged = MergedCandidate(name="Fort", claims=merge_claims([_claimed()]))
    assert merged.status("hours") == "unasked"


def test_a_lead_a_later_pass_confirmed_is_confirmed():
    lead = ClaimFinding(status="lead", source_ids=["s1"], value="10:00-16:00")
    confirmed = ClaimFinding(status="confirmed", source_ids=["s2"], value=" 10:00-16:00")

    merged = merge_claims([_claimed(2, hours=confirmed), _claimed(1, hours=lead)])

    assert merged["hours"].status == "confirmed"
    assert merged["hours"].value == " 10:00-16:00"  # the newest finding's own wording
    assert merged["hours"].source_ids == ["s2", "s1"]


def test_findings_that_disagree_are_contradicted_and_the_merge_picks_neither():
    thirty = ClaimFinding(status="confirmed", source_ids=["s1"], value=30)
    ninety = ClaimFinding(status="confirmed", source_ids=["s2"], value=90)
    closed = ClaimFinding(status="not_applicable", source_ids=["s3"])
    hours = ClaimFinding(status="lead", source_ids=["s4"], value="10-16")

    minutes = merge_claims([_claimed(1, visit_minutes=thirty), _claimed(2, visit_minutes=ninety)])
    status = merge_claims([_claimed(1, hours=closed), _claimed(2, hours=hours)])

    assert minutes["visit_minutes"].status == "contradicted"
    assert minutes["visit_minutes"].value is None
    assert minutes["visit_minutes"].source_ids == ["s1", "s2"]
    assert status["hours"].status == "contradicted"


def test_not_found_gives_way_to_a_finding():
    """Nothing found is not nothing there."""
    missing = ClaimFinding(status="not_found")
    found = ClaimFinding(status="lead", source_ids=["s1"], value="10-16")

    assert merge_claims([_claimed(1, hours=missing), _claimed(2, hours=found)])["hours"] == found
    assert merge_claims([_claimed(1, hours=missing)])["hours"].status == "not_found"


def test_forms_of_visit_agree_whatever_order_they_were_listed_in():
    first = ClaimFinding(status="confirmed", source_ids=["s1"], value=["Walk", "seen from outside"])
    second = ClaimFinding(
        status="confirmed", source_ids=["s1"], value=["Seen from outside", "walk"]
    )

    merged = merge_claims([_claimed(1, visit_forms=first), _claimed(2, visit_forms=second)])

    assert merged["visit_forms"].status == "confirmed"


def test_claim_issues_name_what_was_not_asked_left_out_and_below_its_bar():
    topic = ResearchTopic(name="sights", worker="w", depth="deep", claims=["identity", "hours"])
    result = WorkerResult(
        worker="w",
        task="sights",
        candidates=[
            Candidate(
                name="Fort",
                osm_type="node",
                osm_id=1,
                claims={
                    "hours": ClaimFinding(status="confirmed", source_ids=["blog"], value="9-17"),
                    "access": ClaimFinding(status="not_found"),
                },
            )
        ],
    )
    sources = {"blog": Source(id="blog", title="A blog", tier="editorial")}

    codes = {issue.code: issue for issue in claim_issues(result, topic, sources)}

    assert codes["worker_claim_not_asked"].detail["claims"] == ["node/1: access"]
    assert codes["worker_claim_unreported"].detail["claims"] == ["node/1: identity"]
    assert codes["worker_claim_below_bar"].detail["claims"][0]["claim"] == "hours"
    assert all(issue.severity == "warning" for issue in codes.values())


def test_place_reference_keeps_every_place_under_one_reference():
    # One object can match two categories, so a reference holds a list.
    water = _place(1.0, "water", osm_id=7)
    food = _place(1.0, "food", osm_id=7)
    other = _place(2.0, "water", osm_id=8)

    by_reference = place_reference([water, food, other])

    assert by_reference[("node", 7)] == [water, food]
    assert by_reference[("node", 8)] == [other]


def test_unknown_references_names_only_what_the_run_does_not_hold():
    result = WorkerResult(
        worker="research-sights",
        task="sights",
        candidates=[
            Candidate(name="Known", osm_type="node", osm_id=1),
            Candidate(name="Unknown", osm_type="way", osm_id=2),
            Candidate(name="No reference"),
        ],
    )

    assert unknown_references(result, place_reference([_place(1.0, osm_id=1)])) == ["way/2"]


def test_researched_counts_only_findings_that_cite_a_source():
    merged = MergedCandidates(
        candidates=[
            MergedCandidate(
                osm_type="node", osm_id=1, name="Cited", findings=[_finding("s2", "s1")]
            ),
            MergedCandidate(osm_type="node", osm_id=2, name="Uncited", findings=[_finding()]),
            MergedCandidate(osm_type="node", osm_id=3, name="Not researched"),
            MergedCandidate(name="No reference", findings=[_finding("s3")]),
        ]
    )

    found = researched(merged)

    assert found.references == frozenset({("node", 1)})
    assert found.names == {("node", 1): "Cited"}
    assert found.source_ids == {("node", 1): ["s1", "s2"]}
    # A finding citing nothing is reported, not silently dropped (D-17, D-29).
    assert found.without_a_source == ["Uncited"]


def test_researched_counts_only_the_sources_of_a_claim_answered_about_the_place():
    """A source cited beside a not_found claim settled nothing about the place (D-64)."""
    beside = CandidateFinding(
        worker="research-services",
        task="services",
        name_as_returned="Przystan",
        source_ids=["osm-food-1", "calendar"],
        claims={
            "identity": ClaimFinding(
                status="confirmed", value="as found", source_ids=["osm-food-1"]
            ),
            "hours": ClaimFinding(status="not_found"),
        },
    )
    only_beside = beside.model_copy(update={"claims": {"hours": ClaimFinding(status="not_found")}})
    merged = MergedCandidates(
        candidates=[
            MergedCandidate(osm_type="node", osm_id=1, name="Przystan", findings=[beside]),
            MergedCandidate(osm_type="node", osm_id=2, name="Shop", findings=[only_beside]),
        ]
    )

    found = researched(merged)

    assert found.source_ids == {("node", 1): ["osm-food-1"]}
    assert found.without_a_source == ["Shop"]


def test_an_empty_researched_counts_nothing():
    empty = Researched.empty()

    assert len(empty) == 0
    assert empty.to_dict()["counted"] == []
    assert empty.to_dict()["merged_candidates"] is None


def _pass(version: int, *osm_ids: int) -> ResearchPlan:
    topic = ResearchTopic(
        name="sights",
        worker="research-sights",
        depth="deep",
        retrieval_quota=12,
        claims=["hours"],
        candidates=[ResearchCandidate(osm_type="node", osm_id=i) for i in osm_ids],
    )
    return ResearchPlan(version=version, day=1, from_km=0.0, to_km=64.7, topics=[topic])


def test_each_days_newest_plan_is_owed_an_answer_and_a_superseded_one_is_not():
    """D-71 per day: a multi-day run's day 1 unanswered is refused, whatever day 2 holds."""
    day_2 = _pass(3, 4).model_copy(update={"day": 2})
    answered_day_2 = WorkerResult(worker="research-sights", task="Sights", research_plan_version=3)

    unanswered = unanswered_topics([answered_day_2], [_pass(1, 1), _pass(2, 2), day_2])

    # Plan 1 was superseded by plan 2 of its day, unanswered, and is owed nothing.
    assert [issue.detail for issue in unanswered] == [
        {"topic": "sights", "worker": "research-sights", "research_plan": 2, "day": 1}
    ]


def test_a_result_that_found_nothing_answers_its_topic():
    """Unanswered is no saved result, never a fact not found."""
    not_found = WorkerResult(
        worker="research-sights",
        task="Sights",
        research_plan_version=1,
        candidates=[
            Candidate(
                name="Zamek",
                osm_type="node",
                osm_id=1,
                claims={"hours": ClaimFinding(status="not_found")},
            )
        ],
    )
    empty = WorkerResult(
        worker="research-sights",
        task="Sights",
        research_plan_version=1,
        uncertainties=["No page for the castle answered; nothing to cite."],
    )

    assert unanswered_topics([not_found], [_pass(1, 1)]) == []
    assert unanswered_topics([empty], [_pass(1, 1)]) == []
    assert [issue.code for issue in unanswered_topics([], [_pass(1, 1)])] == [
        "research_topic_unanswered"
    ]


def test_a_stamped_result_joins_the_topic_of_its_own_plan():
    """A recorded run: a place asked for in both passes made the candidate join ambiguous."""
    plans = [_pass(1, 1, 2), _pass(2, 2)]
    result = WorkerResult(
        worker="research-sights",
        task="sights",
        candidates=[Candidate(name="Palace", osm_type="node", osm_id=2)],
    )

    assert topic_for(result, plans) is None  # unstamped: both topics hold node 2
    stamped = result.model_copy(update={"research_plan_version": 2})
    assert topic_for(stamped, plans) is plans[1].topics[0]
    gone = result.model_copy(update={"research_plan_version": 3})
    assert topic_for(gone, plans) is None


def test_researched_counts_a_merged_candidate_by_its_reference():
    merged = MergedCandidates(
        candidates=[
            MergedCandidate(osm_type="way", osm_id=5, name="Fort", findings=[_finding("s1")])
        ]
    )

    assert researched(merged).references == frozenset({("way", 5)})


def _plan_with_empty_services() -> tuple[ResearchTopic, ResearchPlan]:
    topic = ResearchTopic(
        name="services",
        worker="research-services",
        depth="shallow",
        retrieval_quota=4,
        claims=["hours"],
    )
    plan = ResearchPlan(day=1, from_km=0.0, to_km=64.7, topics=[topic], notes="Food plentiful.")
    return topic, plan


def test_a_not_delegated_result_reads_water_from_the_water_row():
    """D-35: water points have no gap of their own to quote."""
    topic, plan = _plan_with_empty_services()
    water = {
        "answered_from": ["supplies", "food"],
        "water_points": "not_searched",
        "longest_gap": {"from_km": 24.6, "to_km": 48.0, "length_km": 23.4},
    }

    result = not_delegated_result(topic, plan, {"water": {"found": 1}, "food": {"found": 3}}, water)

    assert (
        "water: from supplies, food, longest gap km 24.6-48.0 (23.4 km), water points not searched"
        in result.budget_note
    )


def test_a_not_delegated_result_without_figures_says_they_are_unknown():
    topic, plan = _plan_with_empty_services()

    result = not_delegated_result(topic, plan, {})

    assert result.delegated is False
    assert result.retrievals_spent == 0
    assert "Food plentiful." in result.budget_note
    assert "rests on is unknown" in result.budget_note
    assert not result.budget_note.endswith(": .")


def test_a_not_delegated_result_reads_the_gap_and_what_covers_it():
    topic, plan = _plan_with_empty_services()
    categories = {
        "water": {
            "found": 1,
            "longest_gap": {"from_km": 18.0, "to_km": 62.0, "length_km": 44.0},
            "longest_gap_covered_by": [{"category": "food", "count": 26}],
        }
    }

    result = not_delegated_result(topic, plan, categories)

    assert "water: longest gap km 18.0-62.0 (44.0 km), inside it food 26" in result.budget_note


def test_the_merge_shows_the_newest_plans_finding_first():
    """D-76: a claim's disagreement is between passes."""
    from gpx_to_trip.research import merge_worker_results

    fort = _place(1.0, "attraction", osm_id=5)

    def result(version: int, value: str) -> WorkerResult:
        hours = ClaimFinding(status="lead", source_ids=["s1"], value=value)
        return WorkerResult(
            worker="research-sights",
            task="sights",
            research_plan_version=version,
            candidates=[Candidate(name="Fort", osm_type="node", osm_id=5, claims={"hours": hours})],
        )

    merge = merge_worker_results([result(1, "10-16"), result(2, "closed")], [], [fort])

    (candidate,) = merge.candidates
    assert [f.research_plan_version for f in candidate.findings] == [2, 1]
    assert candidate.status("hours") == "contradicted"


def test_the_merge_refuses_a_candidate_the_run_never_discovered():
    """A result written past save-worker-result: the merge cannot say what place it means."""
    from gpx_to_trip.research import merge_worker_results

    fort = _place(1.0, "attraction", osm_id=5)
    hours = ClaimFinding(status="lead", source_ids=["s1"], value="10-16")
    result = WorkerResult(
        worker="research-sights",
        task="sights",
        research_plan_version=1,
        candidates=[
            Candidate(name="Fort", osm_type="node", osm_id=5, claims={"hours": hours}),
            Candidate(name="Elsewhere", osm_type="node", osm_id=99, claims={"hours": hours}),
        ],
    )

    merge = merge_worker_results([result], [], [fort])

    issue = next(i for i in merge.issues if i.code == "merged_candidate_not_discovered")
    assert issue.severity == "error"
    assert issue.detail == {"candidates": ["research-sights: node/99"], "total": 1}
    assert [c.osm_id for c in merge.candidates] == [5]


def _topic_of(*osm_ids: int) -> ResearchTopic:
    return ResearchTopic(
        name="sights",
        worker="research-sights",
        depth="deep",
        claims=["hours"],
        candidates=[ResearchCandidate(osm_type="node", osm_id=i) for i in osm_ids],
    )


def test_the_spend_per_candidate_is_derived_from_the_records_that_name_it():
    """D-77: one retrieval for two candidates counts for both."""
    from gpx_to_trip.models import FailedResearch, NotResearched
    from gpx_to_trip.research import candidate_spend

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
    from gpx_to_trip.research import candidate_ref_issues

    result = WorkerResult(
        worker="research-sights",
        task="sights",
        candidates=[Candidate(name="Mill", claims={})],
        sources=[Source(id="s1", title="x", candidate_refs=["node/1", "Mill", "node/9"])],
    )

    (issue,) = candidate_ref_issues(result, _topic_of(1))

    assert issue.severity == "error"
    assert issue.detail["refs"] == ["node/9"]


# --- a floor and a cap per candidate (D-77) ---------------------------------


def test_the_cap_is_twice_the_even_share_and_never_below_two():
    from gpx_to_trip.research import candidate_cap

    assert candidate_cap(12, 8) == 4  # the fortress took 7 of these
    assert candidate_cap(12, 12) == 2
    assert candidate_cap(5, 1) == 10


def _budgeted(quota: int, *osm_ids: int, **topic) -> ResearchPlan:
    plan = _pass(1, *osm_ids)
    (only,) = plan.topics
    return plan.model_copy(
        update={"topics": [only.model_copy(update={"retrieval_quota": quota, **topic})]}
    )


def test_the_plan_is_filled_with_each_topics_cap():
    from gpx_to_trip.research import fill_candidate_caps

    plan, issues = fill_candidate_caps(_budgeted(12, *range(1, 9)))

    assert plan.topics[0].candidate_cap == 4
    assert "ceil(quota / candidates)" in plan.topics[0].candidate_cap_reason
    assert not issues


def test_more_candidates_than_the_quota_cannot_meet_the_floor():
    from gpx_to_trip.research import fill_candidate_caps

    _, issues = fill_candidate_caps(_budgeted(2, 1, 2, 3))

    assert [issue.code for issue in issues] == ["research_candidates_over_quota"]
    assert issues[0].severity == "error"


def test_a_stated_cap_needs_its_reason():
    from gpx_to_trip.research import fill_candidate_caps

    _, refused = fill_candidate_caps(_budgeted(12, 1, 2, candidate_cap=8))
    plan, stated = fill_candidate_caps(
        _budgeted(12, 1, 2, candidate_cap=8, candidate_cap_reason="the fort is the day")
    )

    assert refused[0].code == "research_candidate_cap_unexplained"
    assert plan.topics[0].candidate_cap == 8
    assert stated[0].code == "research_candidate_cap_stated"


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
    from gpx_to_trip.research import floor_issues

    return {issue.code for issue in floor_issues(result, topic)}


def _capped(cap: int, *osm_ids: int) -> ResearchTopic:
    return _topic_of(*osm_ids).model_copy(update={"retrieval_quota": 12, "candidate_cap": cap})


def test_every_candidate_once_then_deeper_is_clean():
    topic = _capped(4, 1, 2)
    result = _spent(_at(1, "node/1"), _at(2, "node/2"), _at(3, "node/1"))

    assert _codes(result, topic) == set()


def test_a_candidate_at_zero_needs_its_reason():
    from gpx_to_trip.models import NotResearched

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


def test_a_second_retrieval_before_anothers_first_is_not_breadth_first():
    topic = _capped(4, 1, 2)
    late = _spent(_at(1, "node/1"), _at(2, "node/1"), _at(3, "node/2"))

    assert _codes(late, topic) == {"worker_not_breadth_first"}


def test_a_deepened_candidate_beside_one_left_for_the_quota_is_not_breadth_first():
    from gpx_to_trip.models import NotResearched

    topic = _capped(4, 1, 2)
    result = _spent(
        Source(id="a", title="p", candidate_refs=["node/1"]),
        Source(id="b", title="p", candidate_refs=["node/1"]),
        not_researched=[NotResearched(candidate_ref="node/2", reason="quota_spent")],
    )

    assert _codes(result, topic) == {"worker_not_breadth_first"}


def test_a_riders_candidate_left_at_zero_is_named_whatever_the_reason():
    """8a run: the rider's meal shop was left at quota_spent."""
    from gpx_to_trip.models import NotResearched

    topic = _capped(4, 1, 2)
    rider = topic.candidates[1].model_copy(update={"selected_by": "rider"})
    topic = topic.model_copy(update={"candidates": [topic.candidates[0], rider]})
    result = _spent(
        _at(1, "node/1"),
        not_researched=[NotResearched(candidate_ref="node/2", reason="quota_spent")],
    )

    assert _codes(result, topic) == {"worker_rider_candidate_unresearched"}
    assert _codes(_spent(_at(1, "node/1"), _at(2, "node/2")), topic) == set()


# --- what research returned, queried (D-94) ----------------------------------


def _merged_two() -> MergedCandidates:
    return MergedCandidates(
        candidates=[
            MergedCandidate(
                osm_type="node",
                osm_id=1,
                name="Twierdza Srebrna Góra",
                claims={"hours": ClaimFinding(status="confirmed", source_ids=["s1"], value="9-17")},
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
                claims={"hours": ClaimFinding(status="lead", source_ids=["s2"], value="park")},
                findings=[
                    _claimed(hours=ClaimFinding(status="lead", source_ids=["s2"], value="park"))
                ],
            ),
        ]
    )


def _answered() -> tuple[WorkerResult, list[dict]]:
    from gpx_to_trip.models import FailedResearch, NotResearched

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

    found = query_research(_merged_two(), [result], rows, names={"node/3": "Krzyż"}).to_dict()

    first, second = found["candidates"]
    assert first["claims"]["hours"] == {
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

    by_name = query_research(_merged_two(), [result], rows, name="srebrna gora")
    by_status = query_research(_merged_two(), [result], rows, status="lead")

    assert [c["ref"] for c in by_name.candidates] == ["node/1"]
    assert [c["ref"] for c in by_status.candidates] == ["node/2"]
    assert by_name.unreached == []  # a filtered query lists only what it names


def test_a_candidate_no_worker_was_given_has_unknown_spend():
    found = query_research(_merged_two(), [], [])

    assert {c["retrievals"] for c in found.candidates} == {None}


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


# --- a worker's result reviewed before it is saved ------------------------


def test_a_reviewed_result_carries_the_tools_figures_and_the_runs_records():
    from datetime import UTC, timedelta

    from gpx_to_trip.research import review_worker_result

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
    from gpx_to_trip.research import review_worker_result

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


def test_a_brief_takes_the_prefetch_only_when_made_from_the_plans_ranking():
    from gpx_to_trip.models import Prefetch
    from gpx_to_trip.research import prefetch_state

    plan = ResearchPlan(day=1, from_km=0.0, to_km=1.0, topics=[_topic_of(1)]).model_copy(
        update={"ranking": "places/ranking-v2.json", "ranking_version": 2}
    )
    same = Prefetch(
        ranking="places/ranking-v2.json", ranking_version=2, limit=5, made=0, failed=0, elapsed_s=0
    )
    other = same.model_copy(update={"ranking": "places/ranking-v1.json", "ranking_version": 1})

    assert prefetch_state(False, same, "p", plan) == ("off", [])
    assert prefetch_state(True, None, None, plan) == ("not_run", [])
    assert prefetch_state(True, same, "p", plan) == ("used", [])
    state, (issue,) = prefetch_state(True, other, "p", plan)
    assert (state, issue.code) == ("other_ranking", "research_prefetch_other_ranking")


def test_a_merge_is_counted_and_a_missing_result_named():
    from gpx_to_trip.research import allocated_by, merge_counts, results_missing_issue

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
