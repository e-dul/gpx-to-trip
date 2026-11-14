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
    WorkerResult,
)
from gpx_to_trip.research import (
    Researched,
    claim_key,
    latest_merged_candidates,
    place_reference,
    researched,
    researched_from,
    unknown_references,
)


def _finding(*source_ids: str) -> CandidateFinding:
    return CandidateFinding(
        worker="research-sights",
        task="sights",
        name_as_returned="Fort",
        source_ids=list(source_ids),
    )


def test_claim_key_ignores_case_and_spacing_only():
    assert claim_key("  Opening   hours ") == claim_key("opening hours")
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


def test_researched_from_reads_a_merged_candidates_file(tmp_path):
    merged = MergedCandidates(
        candidates=[
            MergedCandidate(osm_type="way", osm_id=5, name="Fort", findings=[_finding("s1")])
        ]
    )
    path = tmp_path / "merged-candidates-1.json"
    path.write_text(merged.model_dump_json(), encoding="utf-8")

    assert researched_from(path).references == frozenset({("way", 5)})
