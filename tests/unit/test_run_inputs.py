"""What a call reads from a run: the inputs a document was built from, and which are stale."""

from __future__ import annotations

from gpx_to_trip.run_inputs import superseded_inputs
from gpx_to_trip.runs import create_run


def test_superseded_inputs_name_the_newest_of_an_own_input(tmp_path):
    """D-56: a plan built on request v1 when the run holds v3."""
    run = create_run("chain", runs_dir=tmp_path)
    v1 = run.write_revision("request-record", {"v": 1}, directory="input")
    plan = run.write_revision("plan", {"p": 1}, directory="plans", derived_from=[v1.relative])
    assert superseded_inputs(run, plan.relative) == []

    run.write_revision("request-record", {"v": 2}, directory="input")
    run.write_revision("request-record", {"v": 3}, directory="input")

    assert superseded_inputs(run, plan.relative) == [
        {
            "document": "input/request-record-v1.json",
            "superseded_by": "input/request-record-v3.json",
        }
    ]
    # A document the run never recorded has no inputs to read.
    assert superseded_inputs(run, "plans/elsewhere.json") == []


def test_a_plan_holding_the_newest_of_each_input_is_current(tmp_path):
    """A recorded run warned on every plan of three, listing 12 to 17 earlier
    versions, though each plan held the newest of every input: the stale ones
    came in through the research chain (a research plan built on request v2).
    Only the plan's own inputs are read; one of them older is still warned.
    """
    run = create_run("chain", runs_dir=tmp_path)
    v1 = run.write_revision("request-record", {"v": 1}, directory="input")
    research = run.write_document(
        "research-plan", {"r": 1}, directory="workers", derived_from=[v1.relative]
    )
    merged = run.write_revision(
        "merged-candidates", {"m": 1}, directory="workers", derived_from=[research.relative]
    )
    v2 = run.write_revision("request-record", {"v": 2}, directory="input")
    candidates = run.write_revision(
        "stop-candidates", {"c": 1}, directory="stops", derived_from=[v2.relative]
    )
    plan = run.write_revision(
        "plan",
        {"p": 1},
        directory="plans",
        derived_from=[v2.relative, candidates.relative, merged.relative],
    )
    on_v1 = run.write_revision(
        "plan", {"p": 2}, directory="plans", derived_from=[v1.relative, merged.relative]
    )

    assert superseded_inputs(run, plan.relative) == []
    assert superseded_inputs(run, on_v1.relative) == [
        {"document": v1.relative, "superseded_by": v2.relative}
    ]
