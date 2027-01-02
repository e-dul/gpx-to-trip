"""What a step or a command reads a run through: the picks, the pass, a model, the inputs outside the run."""

from __future__ import annotations

import pytest
from helpers.cli_helpers import _new_run
from helpers.paths import FIXTURES

from gpx_to_trip.constants.research import MERGED_CANDIDATES, RESEARCH_PLAN
from gpx_to_trip.models.research import ClaimFinding, MergedCandidate, MergedCandidates
from gpx_to_trip.models.research_plan import ResearchCandidate, ResearchPlan, ResearchTopic
from gpx_to_trip.models.stages import StageSelection
from gpx_to_trip.run_inputs import document_read
from gpx_to_trip.runs import create_run, open_run
from gpx_to_trip.steps.reading import (
    outside_run_issues,
    pick_minutes,
    read_discovered,
    read_model,
    rider_picks,
)
from gpx_to_trip.types.result import Refusal


def _plan(version: int, *candidates: ResearchCandidate) -> ResearchPlan:
    return ResearchPlan(
        version=version,
        day=1,
        from_km=0.0,
        to_km=60.0,
        topics=[
            ResearchTopic(
                name="sights",
                worker="research-sights",
                depth="deep",
                claims=["identity", "visit_minutes"],
                candidates=list(candidates),
            )
        ],
    )


def _merged(**minutes: ClaimFinding) -> MergedCandidates:
    return MergedCandidates(
        candidates=[
            MergedCandidate(
                osm_type="node",
                osm_id=int(ref.removeprefix("n")),
                name=ref,
                claims={"visit_minutes": f},
            )
            for ref, f in minutes.items()
        ]
    )


def test_the_picks_are_the_newest_briefs_rider_candidates_with_confirmed_minutes(capsys, tmp_path):
    run = open_run(_new_run(capsys, tmp_path))
    rider = ResearchCandidate(osm_type="node", osm_id=1, selected_by="rider")
    planner = ResearchCandidate(osm_type="node", osm_id=2)
    later = ResearchCandidate(osm_type="node", osm_id=3, selected_by="rider")
    for plan in (_plan(1, rider, planner), _plan(2, later, planner)):
        run.write_document(RESEARCH_PLAN, plan.model_dump(mode="json"), directory="workers")

    # The worker's newest brief of the day holds the picks: briefed again, the earlier goes.
    assert rider_picks(run) == ("node/3",)
    assert pick_minutes(run, None) == {"node/3": None}

    # A plan for the other topic briefs no sights worker again: the picks stay.
    services = _plan(3).model_copy(
        update={
            "topics": [
                _plan(3)
                .topics[0]
                .model_copy(update={"name": "services", "worker": "research-services"})
            ]
        }
    )
    run.write_document(RESEARCH_PLAN, services.model_dump(mode="json"), directory="workers")
    assert rider_picks(run) == ("node/3",)

    merged = _merged(
        n3=ClaimFinding(status="confirmed", source_ids=["s1"], value=30.0),
    )
    run.write_revision(MERGED_CANDIDATES, merged.model_dump(mode="json"), directory="workers")
    path = document_read(run, MERGED_CANDIDATES).path
    assert pick_minutes(run, path) == {"node/3": 30.0}

    lead = _merged(n3=ClaimFinding(status="lead", source_ids=["s1"], value=30.0))
    run.write_revision(MERGED_CANDIDATES, lead.model_dump(mode="json"), directory="workers")
    # A lead is no figure the rider is told as one: unknown, never a default.
    assert pick_minutes(run, document_read(run, MERGED_CANDIDATES).path) == {"node/3": None}


def test_outside_run_issues_reports_one_issue_per_severity():
    rows = [
        {"severity": "error", "role": "schedule", "path": "/elsewhere/a.json"},
        {"severity": "error", "role": "plan", "path": "/elsewhere/b.json"},
        {"severity": "warning", "role": "request", "path": "/notes/r.json"},
    ]

    issues = outside_run_issues("save-plan", rows, "runs/x")

    assert [(i.code, i.severity) for i in issues] == [
        ("input_outside_the_run", "error"),
        ("input_not_in_the_run", "warning"),
    ]
    assert len(issues[0].detail["inputs"]) == 2
    assert issues[0].detail["run"] == "runs/x"
    assert outside_run_issues("save-plan", [], "runs/x") == []


def _pass(run, source_ids):
    places = run.write_document(
        "places",
        {
            "places": [
                {
                    "osm_type": "node",
                    "osm_id": 1,
                    "category": "food",
                    "name": "Bar",
                    "lat": 50.0,
                    "lon": 16.0,
                    "at_km": 3.0,
                    "offset_m": 40.0,
                }
            ],
            "categories": {"food": {"status": "ok", "radius_m": 500.0}},
        },
        directory="places",
    )
    run.write_document(
        "sources",
        [{"id": source_id} for source_id in source_ids],
        directory="places",
        derived_from=[places.relative],
    )
    return places


def test_a_pass_is_read_with_the_register_its_manifest_row_names(tmp_path):
    """The register is found by provenance, not by renaming the file (D-43)."""
    run = create_run("register", runs_dir=tmp_path)
    first = _pass(run, ["osm-food-1"])
    second = _pass(run, ["osm-food-2"])

    assert read_discovered(run, first.path).source_ids == {"food": ["osm-food-1"]}
    assert read_discovered(run, second.path).source_ids == {"food": ["osm-food-2"]}


def test_a_pass_without_a_recorded_register_has_no_source_ids(tmp_path):
    run = create_run("register", runs_dir=tmp_path)
    places = _pass(run, ["osm-food-1"])
    outside = tmp_path / "places-001.json"
    outside.write_text(places.path.read_text(encoding="utf-8"), encoding="utf-8")

    discovered = read_discovered(run, outside)

    assert [place.osm_id for place in discovered.places] == [1]
    assert discovered.source_ids == {}


def test_read_model_returns_the_document_as_its_model(tmp_path):
    draft = FIXTURES / "scenarios" / "route-1" / "inputs" / "066-selection-draft.json"

    selection = read_model(draft, StageSelection, "selection_invalid", "the draft")

    assert selection == StageSelection.model_validate_json(draft.read_text(encoding="utf-8"))


@pytest.mark.parametrize(
    ("content", "reason"),
    [
        (None, "No such file"),
        ("{not json", "Invalid JSON"),
        ("{}", "variant_id: Field required; reason: "),
    ],
    ids=["missing", "not-json", "wrong-shape"],
)
def test_read_model_refuses_what_it_cannot_read_under_the_code_it_was_given(
    tmp_path, content, reason
):
    path = tmp_path / "draft.json"
    if content is not None:
        path.write_text(content, encoding="utf-8")

    with pytest.raises(Refusal) as refused:
        read_model(path, StageSelection, "selection_invalid", "the selection draft")

    assert refused.value.code == "selection_invalid"
    assert refused.value.message.startswith("Could not read the selection draft: ")
    assert reason in refused.value.message
