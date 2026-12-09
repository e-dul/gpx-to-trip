"""What a call reads from a run: the inputs a document was built from, and which are stale."""

from __future__ import annotations

from gpx_to_trip.run_inputs import superseded_inputs
from gpx_to_trip.runs import create_run


def test_superseded_inputs_walk_the_derivation_and_name_the_newest(tmp_path):
    """D-56: a plan built on request v1, through a day, when the run holds v3."""
    run = create_run("chain", runs_dir=tmp_path)
    v1 = run.write_revision("request-record", {"v": 1}, directory="input")
    day = run.write_document("day", {"d": 1}, directory="plans", derived_from=[v1.relative])
    plan = run.write_revision("plan", {"p": 1}, directory="plans", derived_from=[day.relative])
    assert superseded_inputs(run, plan.relative) == []

    run.write_revision("request-record", {"v": 2}, directory="input")
    run.write_revision("request-record", {"v": 3}, directory="input")

    assert superseded_inputs(run, plan.relative) == [
        {
            "document": "input/request-record-v1.json",
            "superseded_by": "input/request-record-v3.json",
        }
    ]
    # A document the run never recorded has no derivation to walk.
    assert superseded_inputs(run, "plans/elsewhere.json") == []


def test_a_revision_the_plan_already_replaced_is_not_stale(tmp_path):
    """A recorded run: plan <- stop-candidates-v4 <- -v3 warned that v3 was superseded.

    v3 is reached only through the revision that replaced it. A stale request
    behind it is still found, and a plan citing v3 itself is still warned.
    """
    run = create_run("chain", runs_dir=tmp_path)
    request = run.write_revision("request-record", {"v": 1}, directory="input")
    v1 = run.write_revision(
        "stop-candidates", {"c": 1}, directory="stops", derived_from=[request.relative]
    )
    v2 = run.write_revision(
        "stop-candidates",
        {"c": 2},
        directory="stops",
        derived_from=[request.relative, v1.relative],
    )
    plan = run.write_revision("plan", {"p": 1}, directory="plans", derived_from=[v2.relative])
    on_v1 = run.write_revision("plan", {"p": 2}, directory="plans", derived_from=[v1.relative])

    assert superseded_inputs(run, plan.relative) == []
    assert superseded_inputs(run, on_v1.relative) == [
        {"document": v1.relative, "superseded_by": v2.relative}
    ]

    run.write_revision("request-record", {"v": 2}, directory="input")
    assert superseded_inputs(run, plan.relative) == [
        {"document": request.relative, "superseded_by": "input/request-record-v2.json"}
    ]
