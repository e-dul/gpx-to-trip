"""The pure parts of `research`: claim comparison, joins on OSM reference, and
what counts as researched.

The §5 funnel itself -- budget, review, merge -- is tested through the CLI in
`tests/cli/test_cli_plan.py`; slice 8a reshapes it, so its direct tests come
with that slice.
"""

from __future__ import annotations

import json

from helpers.place_helpers import _place

from gpx_to_trip.models import (
    Candidate,
    CandidateFinding,
    MergedCandidate,
    MergedCandidates,
    ResearchCandidate,
    ResearchPlan,
    ResearchTopic,
    WorkerResult,
)
from gpx_to_trip.research import (
    Researched,
    claim_key,
    latest_merged_candidates,
    latest_research_plan,
    not_delegated_result,
    place_reference,
    researched,
    researched_from,
    topic_for,
    unknown_references,
)


def _finding(*source_ids: str) -> CandidateFinding:
    return CandidateFinding(
        worker="research-sights",
        task="sights",
        name_as_returned="Fort",
        source_ids=list(source_ids),
    )


def test_claim_key_follows_the_shared_fold():
    assert claim_key("  Opening   hours ") == claim_key("opening hours")
    assert claim_key("Godziny otwarcia zamku") == claim_key("godziny otwarcia zamku")
    assert claim_key("Wstęp płatny") == claim_key("wstep platny")
    assert claim_key("opening hours") != claim_key("entry fee")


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


def test_an_empty_researched_counts_nothing():
    empty = Researched.empty()

    assert len(empty) == 0
    assert empty.to_dict()["counted"] == []
    assert empty.to_dict()["merged_candidates"] is None


def test_latest_merged_candidates_orders_versions_numerically(tmp_path):
    assert latest_merged_candidates(tmp_path) is None

    workers = tmp_path / "workers"
    workers.mkdir()
    for version in (2, 10, 9):
        path = workers / f"merged-candidates-{version}.json"
        path.write_text(json.dumps({"version": version}), encoding="utf-8")

    # A string sort would put 9 after 10.
    assert latest_merged_candidates(tmp_path) == workers / "merged-candidates-10.json"


def test_a_draft_beside_the_research_plans_is_not_a_version(tmp_path):
    """Slice 7f and slice 8: research-plan-draft.json crashed the read with int('draft')."""
    workers = tmp_path / "workers"
    workers.mkdir()
    for name in ("research-plan-1", "research-plan-2", "research-plan-draft"):
        (workers / f"{name}.json").write_text("{}", encoding="utf-8")

    assert latest_research_plan(tmp_path) == workers / "research-plan-2.json"


def _pass(version: int, *osm_ids: int) -> ResearchPlan:
    topic = ResearchTopic(
        name="sights",
        worker="research-sights",
        depth="deep",
        retrieval_quota=12,
        claims=["open on the ride date"],
        candidates=[ResearchCandidate(osm_type="node", osm_id=i) for i in osm_ids],
    )
    return ResearchPlan(version=version, day=1, from_km=0.0, to_km=64.7, topics=[topic])


def test_a_stamped_result_joins_the_topic_of_its_own_plan():
    """Slice 7f: a place asked for in both passes made the candidate join ambiguous."""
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


def test_researched_from_reads_a_merged_candidates_file(tmp_path):
    merged = MergedCandidates(
        candidates=[
            MergedCandidate(osm_type="way", osm_id=5, name="Fort", findings=[_finding("s1")])
        ]
    )
    path = tmp_path / "merged-candidates-1.json"
    path.write_text(merged.model_dump_json(), encoding="utf-8")

    assert researched_from(path).references == frozenset({("way", 5)})


def _plan_with_empty_services() -> tuple[ResearchTopic, ResearchPlan]:
    topic = ResearchTopic(
        name="services",
        worker="research-services",
        depth="shallow",
        retrieval_quota=4,
        claims=["open on the ride date"],
    )
    plan = ResearchPlan(day=1, from_km=0.0, to_km=64.7, topics=[topic], notes="Food plentiful.")
    return topic, plan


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
