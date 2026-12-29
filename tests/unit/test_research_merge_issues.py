"""What a merge says of the claims it could not settle."""

from __future__ import annotations

from gpx_to_trip.models.research import (
    Candidate,
    ClaimFinding,
    WorkerResult,
)
from gpx_to_trip.models.research_plan import ResearchTopic
from gpx_to_trip.research.merge_issues import claim_issues


def test_claim_issues_name_what_was_not_asked_and_left_out():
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
    codes = {issue.code: issue for issue in claim_issues(result, topic)}

    # The bar is the intake's (worker.intake): a confirmed below it is saved a lead.
    assert set(codes) == {"worker_claim_not_asked", "worker_claim_unreported"}
    assert codes["worker_claim_not_asked"].detail["claims"] == ["node/1: access"]
    assert codes["worker_claim_unreported"].detail["claims"] == ["node/1: identity"]
    assert all(issue.severity == "warning" for issue in codes.values())


def test_a_claim_the_prefetch_settled_is_reported_apart_from_one_not_asked():
    """The worker read it from the page the brief handed over; its finding stands (D-79)."""
    topic = ResearchTopic(name="sights", worker="w", depth="deep", claims=["identity", "hours"])
    found = ClaimFinding(status="confirmed", source_ids=["page"], value="x")
    result = WorkerResult(
        worker="w",
        task="sights",
        candidates=[
            Candidate(
                name="Fort",
                osm_type="node",
                osm_id=1,
                claims={"identity": found, "hours": found, "access": found},
            )
        ],
    )

    issues = claim_issues(
        result,
        topic,
        asked_per_candidate={"node/1": ["hours"]},
        settled_by_prefetch={"node/1": {"identity"}},
    )
    codes = {issue.code: issue for issue in issues}

    assert set(codes) == {"worker_claim_settled", "worker_claim_not_asked"}
    assert codes["worker_claim_settled"].detail == {"claims": ["node/1: identity"], "total": 1}
    assert codes["worker_claim_not_asked"].detail["claims"] == ["node/1: access"]
