"""Tests for the research plan's budget, caps and checks."""

from __future__ import annotations

from helpers.place_helpers import _place

from gpx_to_trip.models import (
    ResearchCandidate,
    ResearchPlan,
    ResearchTopic,
)
from gpx_to_trip.research_plan_review import not_delegated_result, place_reference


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


def _budgeted(quota: int, *osm_ids: int, **topic) -> ResearchPlan:
    plan = _pass(1, *osm_ids)
    (only,) = plan.topics
    return plan.model_copy(
        update={"topics": [only.model_copy(update={"retrieval_quota": quota, **topic})]}
    )


def test_place_reference_keeps_every_place_under_one_reference():
    # One object can match two categories, so a reference holds a list.
    water = _place(1.0, "water", osm_id=7)
    food = _place(1.0, "food", osm_id=7)
    other = _place(2.0, "water", osm_id=8)

    by_reference = place_reference([water, food, other])

    assert by_reference[("node", 7)] == [water, food]
    assert by_reference[("node", 8)] == [other]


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


def test_the_cap_is_twice_the_even_share_and_never_below_two():
    from gpx_to_trip.research_plan_review import candidate_cap

    assert candidate_cap(12, 8) == 4  # the fortress took 7 of these
    assert candidate_cap(12, 12) == 2
    assert candidate_cap(5, 1) == 10


def test_the_plan_is_filled_with_each_topics_cap():
    from gpx_to_trip.research_plan_review import fill_candidate_caps

    plan, issues = fill_candidate_caps(_budgeted(12, *range(1, 9)))

    assert plan.topics[0].candidate_cap == 4
    assert "ceil(quota / candidates)" in plan.topics[0].candidate_cap_reason
    assert not issues


def test_more_candidates_than_the_quota_cannot_meet_the_floor():
    from gpx_to_trip.research_plan_review import fill_candidate_caps

    _, issues = fill_candidate_caps(_budgeted(2, 1, 2, 3))

    assert [issue.code for issue in issues] == ["research_candidates_over_quota"]
    assert issues[0].severity == "error"


def test_a_stated_cap_needs_its_reason():
    from gpx_to_trip.research_plan_review import fill_candidate_caps

    _, refused = fill_candidate_caps(_budgeted(12, 1, 2, candidate_cap=8))
    plan, stated = fill_candidate_caps(
        _budgeted(12, 1, 2, candidate_cap=8, candidate_cap_reason="the fort is the day")
    )

    assert refused[0].code == "research_candidate_cap_unexplained"
    assert plan.topics[0].candidate_cap == 8
    assert stated[0].code == "research_candidate_cap_stated"


def _claimed(*claims: str | None) -> ResearchPlan:
    """One topic asking identity, access and hours, its candidates listing ``claims`` each."""
    return ResearchPlan(
        day=1,
        from_km=0.0,
        to_km=60.0,
        topics=[
            ResearchTopic(
                name="sights",
                worker="research-sights",
                depth="deep",
                claims=["identity", "access", "hours"],
                candidates=[
                    ResearchCandidate(
                        osm_type="node", osm_id=i + 1, claims=None if c is None else c.split()
                    )
                    for i, c in enumerate(claims)
                ],
            )
        ],
    )


def test_a_candidate_without_claims_gets_its_topic_s_and_a_list_is_put_in_order():
    from gpx_to_trip.research_plan_review import review_research_plan

    places = [_place(1.0, "attraction", 1), _place(2.0, "attraction", 2)]
    review = review_research_plan(_claimed(None, "hours identity"), places)

    assert [c.claims for c in review.plan.topics[0].candidates] == [
        ["identity", "access", "hours"],
        ["identity", "hours"],
    ]
    assert not review.refused


def test_a_candidate_claim_its_topic_does_not_settle_is_refused():
    from gpx_to_trip.research_plan_review import review_research_plan

    review = review_research_plan(
        _claimed("identity visit_minutes"), [_place(1.0, "attraction", 1)]
    )

    issue = next(i for i in review.issues if i.code == "research_candidate_claims_outside_topic")
    assert issue.severity == "error"
    assert issue.detail["claims"] == ["sights: node/1 visit_minutes"]
