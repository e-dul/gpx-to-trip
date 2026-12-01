"""Tests for the names and figures the research modules share."""

from __future__ import annotations

from gpx_to_trip.research_constants import (
    BRIEF,
    CANDIDATE_FLOOR,
    MERGED_CANDIDATES,
    PREFETCH,
    RANKING,
    REFUSAL_REASONS,
    RESEARCH_PLAN,
    WORKER_RESULT,
)


def test_each_research_document_has_its_own_kind():
    kinds = [RESEARCH_PLAN, WORKER_RESULT, MERGED_CANDIDATES, RANKING, PREFETCH, BRIEF]
    assert len(set(kinds)) == len(kinds)


def test_every_candidate_is_owed_one_retrieval():
    assert CANDIDATE_FLOOR == 1  # D-77


def test_every_refusal_reason_names_a_worker_check():
    assert REFUSAL_REASONS
    assert all(code.startswith("worker_") and reason for code, reason in REFUSAL_REASONS.items())
