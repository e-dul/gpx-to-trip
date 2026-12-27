"""Tests for the claim vocabulary, the merge of the workers' results and what counts as researched."""

from __future__ import annotations

import datetime as dt

import pytest
from helpers.place_helpers import _place
from pydantic import ValidationError

from gpx_to_trip.constants.research import CLAIMS
from gpx_to_trip.models.base import Claim
from gpx_to_trip.models.research import (
    Candidate,
    CandidateFinding,
    ClaimFinding,
    MergedCandidate,
    MergedCandidates,
    WorkerResult,
)
from gpx_to_trip.models.research_plan import ResearchCandidate, ResearchPlan, ResearchTopic
from gpx_to_trip.research.merge import (
    article_name,
    current_topics,
    extends_name,
    merge_claims,
    merge_worker_results,
    replaced_by,
    researched,
    standing_version,
    topic_for,
    unanswered_topics,
    unknown_references,
)
from gpx_to_trip.research.plan_review import place_reference
from gpx_to_trip.types.research import PrefetchAnswer, Researched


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


@pytest.mark.parametrize(
    ("later", "replaced"),
    [
        (_pass(2, 3, 4), {}),  # other places: added to the day, both stand
        (_pass(2, 3, 1), {(1, "research-sights"): 2}),  # place 1 again: replaced
        (_pass(2, 1).model_copy(update={"day": 2}), {}),  # another day's
        (
            _pass(2, 1).model_copy(
                update={"topics": [_pass(2, 1).topics[0].model_copy(update={"worker": "w"})]}
            ),
            {},
        ),  # another worker's
    ],
)
def test_a_brief_is_replaced_only_by_a_later_one_of_its_day_listing_a_place_again(later, replaced):
    assert replaced_by([_pass(1, 1, 2), later]) == replaced


def test_a_brief_replaced_in_turn_stands_as_the_last():
    plans = [_pass(1, 1), _pass(2, 1, 2), _pass(3, 2), _pass(4, 9)]

    replaced = replaced_by(plans)

    assert replaced == {(1, "research-sights"): 2, (2, "research-sights"): 3}
    assert standing_version(1, "research-sights", replaced) == 3
    assert standing_version(4, "research-sights", replaced) == 4
    # Plans 3 and 4 share nothing: both owed.
    assert [p.version for p, _ in current_topics(plans)] == [3, 4]


def test_each_days_newest_plan_is_owed_an_answer_and_a_superseded_one_is_not():
    """D-71 per day: a multi-day run's day 1 unanswered is refused, whatever day 2 holds."""
    day_2 = _pass(3, 4).model_copy(update={"day": 2})
    answered_day_2 = WorkerResult(
        worker="research-sights", task="Sights", research_plan_version=3, retrievals_spent=2
    )

    unanswered = unanswered_topics([answered_day_2], [_pass(1, 1), _pass(2, 1, 2), day_2])

    # Plan 2 lists plan 1's place again: plan 1 was replaced, unanswered, and is owed nothing.
    assert [issue.detail for issue in unanswered] == [
        {"topic": "sights", "worker": "research-sights", "research_plan": 2, "day": 1}
    ]


def test_a_later_plan_for_another_worker_leaves_the_earlier_topic_owed():
    """D-71: one topic per plan; day 1's services plan supersedes nothing of its sights plan."""
    sights = _pass(3, 1)
    services = _pass(4, 2).model_copy(
        update={
            "topics": [
                _pass(4, 2)
                .topics[0]
                .model_copy(update={"name": "services", "worker": "research-services"})
            ]
        }
    )
    answered = WorkerResult(
        worker="research-services", task="Services", research_plan_version=4, retrievals_spent=2
    )

    unanswered = unanswered_topics([answered], [sights, services])

    assert [issue.detail for issue in unanswered] == [
        {"topic": "sights", "worker": "research-sights", "research_plan": 3, "day": 1}
    ]
    assert [(p.version, t.worker) for p, t in current_topics([sights, services])] == [
        (3, "research-sights"),
        (4, "research-services"),
    ]


def test_a_result_that_found_nothing_answers_its_topic():
    """A fact not found is not unanswered: the worker searched."""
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
        retrievals_spent=5,
        uncertainties=["No page for the castle answered; nothing to cite."],
    )

    assert unanswered_topics([not_found], [_pass(1, 1)]) == []
    assert unanswered_topics([empty], [_pass(1, 1)]) == []
    assert [issue.code for issue in unanswered_topics([], [_pass(1, 1)])] == [
        "research_topic_unanswered"
    ]


@pytest.mark.parametrize("spent", [None, 0])
def test_a_delegated_result_with_nothing_found_and_nothing_spent_answers_nothing(spent):
    """D-71: a record that the worker returned nothing is the missing file again."""
    failure = WorkerResult(
        worker="research-sights",
        task="Sights",
        research_plan_version=1,
        failed_research=[{"what": "The worker returned no result.", "candidate_refs": ["node/1"]}],
        retrievals_spent=spent,
    )

    assert [issue.code for issue in unanswered_topics([failure], [_pass(1, 1)])] == [
        "research_topic_unanswered"
    ]


def test_a_topic_not_delegated_is_answered_with_nothing_spent():
    recorded = WorkerResult(
        worker="research-sights",
        task="Sights",
        research_plan_version=1,
        delegated=False,
        retrievals_spent=0,
    )

    assert unanswered_topics([recorded], [_pass(1, 1)]) == []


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


def test_the_merge_shows_the_newest_plans_finding_first():
    """D-76: a claim's disagreement is between passes."""
    from gpx_to_trip.research.merge import merge_worker_results

    fort = _place(1.0, "attraction", osm_id=5)

    def result(version: int, value: str) -> WorkerResult:
        hours = ClaimFinding(status="lead", source_ids=["s1"], value=value)
        return WorkerResult(
            worker="research-sights",
            task="sights",
            research_plan_version=version,
            candidates=[Candidate(name="Fort", osm_type="node", osm_id=5, claims={"hours": hours})],
        )

    saturday = dt.date(2027, 6, 5)
    dates = {("research-sights", 1, None): [saturday], ("research-sights", 2, None): [saturday]}
    merge = merge_worker_results([result(1, "10-16"), result(2, "closed")], [], [fort], (), dates)

    (candidate,) = merge.candidates
    assert [f.research_plan_version for f in candidate.findings] == [2, 1]
    assert candidate.status("hours", saturday) == "contradicted"


def _hours_on(version: int, value: str) -> WorkerResult:
    return WorkerResult(
        worker="research-sights",
        task="sights",
        research_plan_version=version,
        candidates=[
            Candidate(
                name="Fort",
                osm_type="node",
                osm_id=5,
                claims={
                    "identity": ClaimFinding(status="confirmed", source_ids=["w"], value="fort"),
                    "hours": ClaimFinding(status="lead", source_ids=["s1"], value=value),
                },
            )
        ],
    )


def test_findings_for_different_dates_both_stand():
    """D-109: "open on Saturday" and "closed on Sunday" are both true."""
    from gpx_to_trip.research.merge import merge_worker_results

    saturday, sunday = dt.date(2027, 6, 5), dt.date(2027, 6, 6)
    merge = merge_worker_results(
        [_hours_on(1, "10:00-16:00"), _hours_on(2, "closed")],
        [],
        [_place(1.0, "attraction", osm_id=5)],
        (),
        {("research-sights", 1, None): [saturday], ("research-sights", 2, None): [sunday]},
    )

    (candidate,) = merge.candidates
    assert candidate.claim_on("hours", saturday).value == "10:00-16:00"
    assert candidate.claim_on("hours", sunday).value == "closed"
    # Undated claims are compared across passes as before: they agree here.
    assert candidate.status("identity") == "confirmed"
    assert set(candidate.claims) == {"identity"}
    assert "merged_claim_contradicted" not in [i.code for i in merge.issues]
    # Another date is unknown, never one of these answers.
    assert candidate.status("hours", dt.date(2027, 6, 7)) == "unasked"
    assert candidate.status("hours") == "unasked"


def test_a_dated_claim_with_no_date_stays_on_its_finding():
    from gpx_to_trip.research.merge import merge_worker_results

    merge = merge_worker_results(
        [_hours_on(1, "10:00-16:00")], [], [_place(1.0, "attraction", osm_id=5)]
    )

    (candidate,) = merge.candidates
    assert candidate.claims_on == {}
    assert candidate.findings[0].claims["hours"].value == "10:00-16:00"
    assert "merged_claim_undated" in [i.code for i in merge.issues]


def test_a_merge_filing_a_dated_claim_undated_does_not_read():
    """A merge written before the dates: merged again from its results and briefs."""
    with pytest.raises(ValidationError, match="merge-research again"):
        MergedCandidate(
            name="Fort", claims={"hours": ClaimFinding(status="lead", source_ids=["s"], value="x")}
        )


def test_the_store_names_a_plan_still_being_answered():
    from gpx_to_trip.research.merge import open_plans, results_not_merged

    def plan(version: int, day: int) -> ResearchPlan:
        return ResearchPlan(
            version=version,
            day=day,
            from_km=0.0,
            to_km=10.0,
            topics=[
                ResearchTopic(
                    name=f"sights {day}",
                    worker="research-sights",
                    depth="deep",
                    claims=["identity"],
                    candidates=[ResearchCandidate(osm_type="node", osm_id=day)],
                )
            ],
        )

    answered = _hours_on(1, "x")
    opened = open_plans([answered], [plan(1, 1), plan(2, 2)])

    assert [(p.research_plan, p.day, p.topics) for p in opened] == [(2, 2, ["sights 2"])]
    merged = MergedCandidates(results=["/run/workers/worker-result-research-sights-001.json"])
    assert results_not_merged(["worker-result-research-sights-001.json"], merged) == []
    assert results_not_merged(["worker-result-research-sights-002.json"], merged) == [
        "worker-result-research-sights-002.json"
    ]


def test_the_merge_refuses_a_candidate_the_run_never_discovered():
    """A result written past save-worker-result: the merge cannot say what place it means."""
    from gpx_to_trip.research.merge import merge_worker_results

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


def test_a_candidate_asked_for_two_dates_files_its_answer_under_each():
    """D-107, D-109: a place in the night's area, briefed for the evening and the morning."""
    from gpx_to_trip.research.merge import merge_worker_results

    saturday, sunday = dt.date(2027, 6, 5), dt.date(2027, 6, 6)
    merge = merge_worker_results(
        [_hours_on(1, "10:00-16:00")],
        [],
        [_place(1.0, "attraction", osm_id=5)],
        (),
        {
            ("research-sights", 1, None): [saturday],
            ("research-sights", 1, "node/5"): [saturday, sunday],
        },
    )

    (candidate,) = merge.candidates
    assert candidate.findings[0].on == [saturday, sunday]
    assert candidate.claim_on("hours", saturday).value == "10:00-16:00"
    assert candidate.claim_on("hours", sunday).value == "10:00-16:00"


def test_an_articles_title_names_a_place_without_its_disambiguation():
    """D-41: the parenthesis tells Wikipedia's articles apart, not the route's places."""
    assert article_name("Example Castle (Example Province)") == "Example Castle"
    assert article_name("Window Rock (Millbrook)") == "Window Rock"
    assert article_name("Example Castle") == "Example Castle"
    assert article_name("(Untitled)") == "(Untitled)"


@pytest.mark.parametrize(
    ("name", "title", "extends"),
    [
        ("Pałac", "Pałac w Krzyżowej", True),
        ("Ratusz", "Ratusz w Głogowie", True),
        ("Pałac Maltzanów", "Pałac w Miliczu", False),
        ("Ruiny zamku w Miliczu", "Zamek w Miliczu", False),
        ("Ostrężnik", "Zamek Ostrężnik", False),
        ("Jaskinia W Straszykowej Górze", "Jaskinia w Straszykowej Górze", False),
        ("Pałac", "Pałacyk w Krzyżowej", False),
    ],
)
def test_a_title_extends_a_name_only_by_words_after_it(name, title, extends):
    """D-41: a title that begins with the whole name and adds words says which place."""
    assert extends_name(name, title) is extends


def _named(name: str, title: str) -> MergedCandidate:
    """The one candidate the merge makes of a discovered place the prefetch reached."""
    place = _place(12.0, "attraction", osm_id=7, name=name)
    answer = PrefetchAnswer(
        osm_type="node",
        osm_id=7,
        claim="identity",
        source_id="wiki-1",
        value=f"Wikipedia: {title}",
        research_plan_version=1,
        title=title,
    )
    (candidate,) = merge_worker_results([], [_pass(1, 7)], [place], [answer]).candidates
    return candidate


def test_the_merge_names_a_place_by_a_title_that_extends_its_name():
    candidate = _named("Pałac", "Pałac w Krzyżowej (Świdnica County)")
    assert (candidate.name, candidate.name_from, candidate.osm_name) == (
        "Pałac w Krzyżowej",
        "prefetch",
        "Pałac",
    )


@pytest.mark.parametrize(
    ("name", "title"),
    [("Pałac Maltzanów", "Pałac w Miliczu"), ("Ruiny zamku w Miliczu", "Zamek w Miliczu")],
)
def test_the_merge_keeps_the_name_the_rider_was_shown_where_the_title_is_another(name, title):
    """The closing run's day 1: proposed by one name, planned by another."""
    candidate = _named(name, title)
    assert (candidate.name, candidate.name_from, candidate.osm_name) == (name, "discovery", None)
    assert "identity" in candidate.claims
