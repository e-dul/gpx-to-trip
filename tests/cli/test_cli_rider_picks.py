"""The places the rider picked for research, as placement and the fill read them (D-67)."""

from __future__ import annotations

from helpers.cli_helpers import _new_run

from gpx_to_trip.cli.support import pick_minutes, rider_picks
from gpx_to_trip.constants.research import MERGED_CANDIDATES, RESEARCH_PLAN
from gpx_to_trip.models.research import ClaimFinding, MergedCandidate, MergedCandidates
from gpx_to_trip.models.research_plan import ResearchCandidate, ResearchPlan, ResearchTopic
from gpx_to_trip.run_inputs import document_read
from gpx_to_trip.runs import open_run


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
