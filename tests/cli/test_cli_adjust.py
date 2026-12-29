"""adjust-variant, query-break and fit-stops against a run."""

from __future__ import annotations

import json
from pathlib import Path

from helpers.cli_helpers import (
    _found,
    _issue,
    _issue_codes,
    _run,
    _staged_run,
)

from gpx_to_trip.constants.research import MERGED_CANDIDATES, RESEARCH_PLAN, WORKER_RESULT
from gpx_to_trip.models.research import WorkerResult
from gpx_to_trip.models.research_plan import ResearchCandidate, ResearchPlan, ResearchTopic
from gpx_to_trip.models.stop_candidates import (
    PlaceResolution,
    StopCandidate,
    StopCandidates,
    StopReading,
)
from gpx_to_trip.models.stops import candidate_id
from gpx_to_trip.runs import open_run
from gpx_to_trip.stage import proposal
from gpx_to_trip.types.result import EXIT_CHECKS_FAILED, EXIT_INPUT_ERROR, EXIT_OK

# --- the selection and the plan built from it (D-59) ------------------


def _proposed(capsys, tmp_path, single_day_gpx, **request) -> tuple[str, dict]:
    run = _staged_run(capsys, tmp_path, single_day_gpx, 120, {59: 3}, pins={1: 60.0}, **request)
    _, envelope = _run(capsys, "propose-stages", "--run", run)
    return run, envelope["data"]


def _first_break(summary: dict) -> str:
    """The first rule-placed break of a variant summary's first day, as an agent reads it."""
    return next(row["break_id"] for row in summary["days"][0]["stops"] if row["break_id"])


def _select(capsys, tmp_path, run, variant_id, **extra) -> tuple[int, dict]:
    draft = tmp_path / "selection.json"
    draft.write_text(
        json.dumps({"variant_id": variant_id, "reason": "Closest to the preferred day.", **extra})
    )
    return _run(capsys, "select-variant", str(draft), "--run", run)


def _plan_draft(run: str, tmp_path) -> str:
    record = json.loads((Path(run) / "input/request-record-v1.json").read_text())
    draft = tmp_path / "plan.json"
    draft.write_text(json.dumps({"title": "Test", "request": record["request"]}))
    return str(draft)


# --- §6's adjustment (D-60) -------------------------------------------


def test_adjust_variant_writes_the_adjusted_variant_and_save_plan_builds_from_it(
    capsys, tmp_path, single_day_gpx
):
    cafes = [_found("Bar", 40.3, osm_id=501), _found("Bistro", 40.8, osm_id=502)]
    run = _staged_run(
        capsys,
        tmp_path,
        single_day_gpx,
        120,
        {59: 3},
        pins={1: 60.0},
        extra=cafes,
        limits={"max_distance_km": 80.0},
    )
    _, proposed = _run(capsys, "propose-stages", "--run", run)
    chosen = proposed["data"]["variants"][0]["variant_id"]
    _select(capsys, tmp_path, run, chosen)
    draft = tmp_path / "adjustment.json"
    draft.write_text(
        json.dumps(
            {
                "adjustments": [
                    {
                        "break_id": _first_break(proposed["data"]["variants"][0]),
                        "action": "decline",
                        "osm_type": "node",
                        "osm_id": 501,
                        "reason": "Closed for renovation, per the research.",
                    }
                ]
            }
        )
    )

    code, envelope = _run(capsys, "adjust-variant", str(draft), "--run", run)

    assert code == EXIT_OK, envelope
    assert Path(envelope["data"]["path"]).relative_to(run).as_posix() == (
        "stages/adjustment-v1.json"
    )
    row = open_run(run).latest_document("adjustment")
    assert row["derived_from"] == ["stages/selection-v1.json"]

    code, saved = _run(capsys, "save-plan", _plan_draft(run, tmp_path), "--run", run)
    assert code == EXIT_OK, saved
    assert saved["data"]["adjustment"] == "stages/adjustment-v1.json"
    # A recorded run: the message named the selection and not the adjustment
    # the days came from, though the row was right.
    assert "stages/adjustment-v1.json adjusted it" in saved["message"]
    plan = json.loads(Path(saved["data"]["path"]).read_text())
    names = [stop["name"] for stop in plan["days"][0]["stops"]]
    assert "Bistro" in names and "Bar" not in names
    # The day as the chat shows it, one layout at each stage: the variant's
    # without research, the plan's with it, the same stops in both.
    variant_view, plan_view = envelope["data"]["day_view"], saved["data"]["day_view"]
    assert variant_view.startswith("**Day 1**") and "| Research |" not in variant_view
    assert "| Research |" in plan_view
    assert "Bistro" in variant_view and "Bar |" not in variant_view
    assert [
        line.split("|")[4] for line in variant_view.splitlines() if line.startswith("| 1 ")
    ] == [line.split("|")[4] for line in plan_view.splitlines() if line.startswith("| 1 ")]


def test_adjust_variant_applies_nothing_when_one_adjustment_is_wrong(
    capsys, tmp_path, single_day_gpx
):
    run, proposed = _proposed(capsys, tmp_path, single_day_gpx, limits={"max_distance_km": 80.0})
    _select(capsys, tmp_path, run, proposed["variants"][0]["variant_id"])
    draft = tmp_path / "adjustment.json"
    draft.write_text(
        json.dumps(
            {
                "adjustments": [
                    {
                        "break_id": _first_break(proposed["variants"][0]),
                        "action": "settle",
                        "osm_type": "node",
                        "osm_id": 999,
                        "reason": "A place nobody discovered.",
                    }
                ]
            }
        )
    )

    code, envelope = _run(capsys, "adjust-variant", str(draft), "--run", run)

    assert code == EXIT_INPUT_ERROR, envelope["issues"]
    assert "adjusted_place_not_discovered" in _issue_codes(envelope)
    assert open_run(run).latest_document("adjustment") is None


def _empty_draft(tmp_path) -> str:
    draft = tmp_path / "adjustment.json"
    draft.write_text(json.dumps({"adjustments": []}))
    return str(draft)


def _write_research(run: str, results: int, merged: int | None) -> None:
    """One day-1 research plan, ``results`` saved results answering it, and a merge of the
    first ``merged`` of them (none where None), as the run records them."""
    opened = open_run(run)
    plan = ResearchPlan(
        version=1,
        day=1,
        from_km=0.0,
        to_km=10.0,
        topics=[
            ResearchTopic(
                name="sights",
                worker="research-sights",
                depth="deep",
                claims=["identity"],
                candidates=[ResearchCandidate(osm_type="node", osm_id=1)],
            )
        ],
    )
    opened.write_document(RESEARCH_PLAN, plan.model_dump(mode="json"), directory="workers")
    paths = [
        str(
            opened.write_document(
                WORKER_RESULT,
                WorkerResult(
                    worker="research-sights", task="sights", research_plan_version=1
                ).model_dump(mode="json"),
                directory="workers",
                discriminator="research-sights",
            ).path
        )
        for _ in range(results)
    ]
    if merged is not None:
        opened.write_revision(
            MERGED_CANDIDATES, {"results": paths[:merged], "candidates": []}, directory="workers"
        )


def _declining_draft(tmp_path, proposed: dict) -> str:
    """A draft adjusting day 1's first break: refused before it is applied, or after."""
    draft = tmp_path / "adjustment.json"
    draft.write_text(
        json.dumps(
            {
                "adjustments": [
                    {
                        "break_id": _first_break(proposed["variants"][0]),
                        "action": "decline",
                        "osm_type": "node",
                        "osm_id": 999,
                        "reason": "Not wanted.",
                    }
                ]
            }
        )
    )
    return str(draft)


def test_adjust_variant_refuses_a_result_saved_since_the_newest_merge(
    capsys, tmp_path, single_day_gpx
):
    """A recorded run: a refused merge left the pass-1 list, and the adjustment read it (D-71)."""
    run, proposed = _proposed(capsys, tmp_path, single_day_gpx, limits={"max_distance_km": 80.0})
    _select(capsys, tmp_path, run, proposed["variants"][0]["variant_id"])
    _write_research(run, results=2, merged=1)

    code, envelope = _run(capsys, "adjust-variant", _empty_draft(tmp_path), "--run", run)

    assert code == EXIT_CHECKS_FAILED
    issue = _issue(envelope, "research_not_merged")
    assert issue["detail"]["results_not_merged"] == ["worker-result-research-sights-002.json"]
    assert issue["detail"]["merged_candidates"] == "merged-candidates-v1.json"
    assert open_run(run).latest_document("adjustment") is None


def test_adjust_variant_refuses_only_the_day_whose_research_is_open(
    capsys, tmp_path, single_day_gpx
):
    """D-109: a plan still being answered holds back its own day, never another's."""
    run, proposed = _proposed(capsys, tmp_path, single_day_gpx, limits={"max_distance_km": 80.0})
    _select(capsys, tmp_path, run, proposed["variants"][0]["variant_id"])
    _write_research(run, results=0, merged=None)

    draft = _declining_draft(tmp_path, proposed)
    code, envelope = _run(capsys, "adjust-variant", draft, "--run", run)
    assert code == EXIT_CHECKS_FAILED
    assert _issue(envelope, "research_not_merged")["detail"]["open"] == [
        {"research_plan": 1, "day": 1, "topics": ["sights"]}
    ]

    # Adjusting no break of day 1 reads nothing day 1's research is still to give.
    code, envelope = _run(capsys, "adjust-variant", _empty_draft(tmp_path), "--run", run)
    assert code == EXIT_OK, envelope


def test_adjust_variant_reads_a_merge_of_every_saved_result(capsys, tmp_path, single_day_gpx):
    run, proposed = _proposed(capsys, tmp_path, single_day_gpx, limits={"max_distance_km": 80.0})
    _select(capsys, tmp_path, run, proposed["variants"][0]["variant_id"])
    _write_research(run, results=1, merged=1)

    code, envelope = _run(capsys, "adjust-variant", _empty_draft(tmp_path), "--run", run)

    assert code == EXIT_OK, envelope


def test_query_break_lists_what_a_break_could_take_with_its_figures(
    capsys, tmp_path, single_day_gpx
):
    """D-60, D-02c: the candidates in reach of a break, from code."""
    cafes = [_found("Bar", 40.3, osm_id=501), _found("Bistro", 40.8, osm_id=502)]
    run = _staged_run(
        capsys,
        tmp_path,
        single_day_gpx,
        120,
        {59: 3},
        pins={1: 60.0},
        extra=cafes,
        limits={"max_distance_km": 80.0},
    )
    _, proposed = _run(capsys, "propose-stages", "--run", run)
    summary = proposed["data"]["variants"][0]
    _select(capsys, tmp_path, run, summary["variant_id"])
    bar = next(row for row in summary["days"][0]["stops"] if row["name"] == "Bar")

    code, envelope = _run(capsys, "query-break", "--break", bar["break_id"], "--run", run)

    assert code == EXIT_OK, envelope
    data = envelope["data"]
    assert data["current"] == "Bar"
    names = [place["name"] for place in data["places"]]
    assert names[:2] == ["Bar", "Bistro"]
    first = data["places"][0]
    assert first["current"] is True and first["detour_min"] == bar["detour_min"]
    assert first["within_stop_time"] is True and data["minutes"] == bar["minutes"]
    assert first["weight"]["value"] >= 1.0 and first["hours"] == "unknown"
    assert first["ref"] == f"{first['osm_type']}/{first['osm_id']}"
    assert data["counts"]["listed"] == len(data["places"]) <= data["counts"]["in_reach"]

    code, missing = _run(capsys, "query-break", "--break", "d9-rest-1.00h", "--run", run)
    assert code == EXIT_INPUT_ERROR and _issue_codes(missing) == {"break_not_found"}


# --- the §4.1 reading of a day's supplies gap (D-88) --------


# --- the meal in a food gap (D-89) ---------------------------------


# --- a settle an earlier selection made (D-89) ----------------------


# --- spare time the rider agreed (D-68) ----------------------


def _spare_time_run(
    capsys, tmp_path, single_day_gpx, taken: dict, lines=(), resolve=(), minutes=20, offset_m=100.0
) -> str:
    """A 60 km day with room; the rider agreed 20 minutes; ``resolve`` places lines."""
    places = [
        _found(
            "Rynek",
            50.0,
            offset_m=offset_m,
            category="attraction",
            osm_id=951,
            tags={"tourism": "attraction"},
        )
    ]
    run = _staged_run(
        capsys,
        tmp_path,
        single_day_gpx,
        60,
        extra=places,
        days=1,
        limits={"max_day_duration_h": 8.0},
        mandatory_stops=list(lines),
        day_terms={1: {"spare_time_taken": [taken]}},
    )
    candidates = [
        StopCandidate(
            candidate_id=candidate_id("mandatory_stops", line),
            reading=StopReading(
                field="mandatory_stops",
                line=line,
                name="Rynek",
                kind="attraction",
                minutes=minutes,
            ),
            outcome=PlaceResolution(
                osm_type="node",
                osm_id=951,
                category="attraction",
                at_km=50.0,
                offset_m=offset_m,
            ),
        )
        for line in resolve
    ]
    open_run(run).write_revision(
        "stop-candidates",
        StopCandidates(
            request_record="input/request-record-v1.json",
            places="places/places-001.json",
            candidates=candidates,
        ).model_dump(mode="json"),
        directory="stops",
    )
    _, proposed = _run(capsys, "propose-stages", "--run", run)
    _select(capsys, tmp_path, run, proposed["data"]["variants"][0]["variant_id"])
    return run


AGREED = {"minutes": 20, "stated": "Yes, 20 min."}


def _fit(capsys, tmp_path, run: str, **draft) -> tuple[int, dict]:
    path = tmp_path / "fit.json"
    path.write_text(json.dumps({"day": 1, **draft}))
    return _run(capsys, "fit-stops", str(path), "--run", run)


def test_fit_stops_prices_a_draft_against_the_agreed_figure_and_the_room(
    capsys, tmp_path, single_day_gpx
):
    """Rule 10: each stop's minutes and detour, the total, and what fits, from code."""
    run = _spare_time_run(capsys, tmp_path, single_day_gpx, AGREED, offset_m=1500.0)
    _, proposed = _run(capsys, "propose-stages", "--run", run)
    room = proposed["data"]["variants"][0]["spare_time"][0]["room_minutes"]
    stops = [
        {"place": "node/951", "minutes": 10},
        {"at_km": 30.0, "minutes": 5, "name": "Church B"},
    ]

    code, envelope = _fit(capsys, tmp_path, run, agreed_minutes=20, stops=stops)

    assert code == EXIT_OK, envelope
    data = envelope["data"]
    rynek, church = data["stops"]
    assert rynek["name"] == "Rynek" and rynek["detour_min"] > 0
    assert rynek["cost_min"] == round(10 + rynek["detour_min"], 1)
    assert church["detour_min"] == 0 and church["cost_min"] == 5
    assert data["total_min"] == round(15 + rynek["detour_min"], 1)
    assert data["over_agreed_min"] == round(data["total_min"] - 20, 1)
    assert data["fit_count"] == 2
    placed = data["spare_time"]
    assert placed["room_minutes"] == round(room - data["adds_min"])
    assert f"the day ends at {placed['day_end_time']}" in envelope["message"]
    # The day as placed, the drafted stops the planner's among the day's own.
    view = data["day_view"]
    assert "| Arrive |" in view
    assert any("Rynek" in line and "planner's" in line for line in view.splitlines())
    assert any("Church B" in line and "planner's" in line for line in view.splitlines())


def test_fit_stops_builds_its_day_once_per_prefix_and_no_variant(
    capsys, tmp_path, single_day_gpx, monkeypatch
):
    """A what-if on one day rebuilds that day only (D-68)."""
    run = _spare_time_run(capsys, tmp_path, single_day_gpx, AGREED)
    built = {"day": 0, "variant": 0}

    def counted(name, function):
        def call(*args, **kwargs):
            built[name] += 1
            return function(*args, **kwargs)

        return call

    # Counted where stage.adjust calls them.
    for name, function in (("day", proposal.build_day), ("variant", proposal.build_variant)):
        monkeypatch.setattr(f"gpx_to_trip.stage.adjust.build_{name}", counted(name, function))
    stops = [{"place": "node/951", "minutes": 10}, {"at_km": 30.0, "minutes": 5, "name": "B"}]

    code, envelope = _fit(capsys, tmp_path, run, agreed_minutes=20, stops=stops)

    assert code == EXIT_OK, envelope
    # None, the first stop, both: one day each, and the variant not built again.
    assert built == {"day": 3, "variant": 0}


def test_fit_stops_quotes_the_day_the_next_proposal_holds(capsys, tmp_path, single_day_gpx):
    """The end and room put to the rider are the ones propose-stages gives once the stop is theirs.

    The oracle is the proposal itself: the same stop as a resolved request line.
    """
    line = "Rynek, 20 min"
    drafted_dir, taken_dir = tmp_path / "drafted", tmp_path / "taken"
    drafted_dir.mkdir()
    taken_dir.mkdir()
    drafted = _spare_time_run(capsys, drafted_dir, single_day_gpx, AGREED, offset_m=800.0)
    taken = _spare_time_run(
        capsys,
        taken_dir,
        single_day_gpx,
        AGREED,
        lines=[line],
        resolve=[line],
        minutes=20,
        offset_m=800.0,
    )

    _, envelope = _fit(capsys, drafted_dir, drafted, stops=[{"place": "node/951", "minutes": 20}])
    _, proposed = _run(capsys, "propose-stages", "--run", taken)

    entry = proposed["data"]["variants"][0]["spare_time"][0]
    placed = envelope["data"]["spare_time"]
    assert (placed["day_end_time"], placed["room_minutes"]) == (
        entry["day_end_time"],
        entry["room_minutes"],
    )


def test_fit_stops_prices_again_a_stop_the_day_holds_at_nothing_more(
    capsys, tmp_path, single_day_gpx
):
    """Run 20261223T082700Z-multi-day-alt: day 2's draft priced after the rider took it read
    16:17 and 42 min of room against the day's 15:48 and 71 -- the stops counted twice."""
    line = "Rynek, 20 min"
    run = _spare_time_run(
        capsys, tmp_path, single_day_gpx, AGREED, lines=[line], resolve=[line], minutes=20
    )
    _, proposed = _run(capsys, "propose-stages", "--run", run)
    entry = proposed["data"]["variants"][0]["spare_time"][0]

    _, envelope = _fit(capsys, tmp_path, run, stops=[{"place": "node/951", "minutes": 20}])

    data = envelope["data"]
    assert data["stops"][0]["cost_min"] > 20
    assert data["stops"][0]["adds_min"] == 0 and data["adds_min"] == 0
    assert data["spare_time"]["day_end_time"] == entry["day_end_time"]
    assert data["spare_time"]["room_minutes"] == entry["room_minutes"]


def test_fit_stops_prices_a_stop_that_takes_in_a_break_at_what_it_adds(
    capsys, tmp_path, single_day_gpx
):
    """A stop just after a rule break folds it (D-85): the day moves by less than the stop's
    cost, and the response says which break it took in."""
    run = _spare_time_run(capsys, tmp_path, single_day_gpx, AGREED)
    held = open_run(run)
    stages = json.loads(
        (held.path / held.latest_document("stages")["path"]).read_text(encoding="utf-8")
    )
    rest = next(
        stop
        for stop in stages["variants"][0]["days"][0]["schedule"]["stops"]
        if stop["kind"] == "rest"
    )

    _, envelope = _fit(capsys, tmp_path, run, stops=[{"at_km": rest["at_km"] + 1.0, "minutes": 5}])

    (row,) = envelope["data"]["stops"]
    assert row["adds_min"] < row["cost_min"]
    assert "break_absorbed_by_rider_stop" in _issue_codes(envelope)
    # A 5-min stop taking in a longer rest ends the day earlier: said so, never «-N min later».
    assert envelope["data"]["adds_min"] < 0
    assert f"{-envelope['data']['adds_min']:g} min earlier" in envelope["message"]
    assert "min later" not in envelope["message"]


def test_fit_stops_says_a_move_of_a_break_its_stop_takes_in_is_not_carried(
    capsys, tmp_path, single_day_gpx
):
    """D-89: the day built with the draft has no such break, so the move goes, said.

    Indexed without a check, the moved break crashed the call (KeyError)."""
    run = _spare_time_run(capsys, tmp_path, single_day_gpx, AGREED)
    held = open_run(run)
    stages = json.loads(
        (held.path / held.latest_document("stages")["path"]).read_text(encoding="utf-8")
    )
    rest = next(
        stop
        for stop in stages["variants"][0]["days"][0]["schedule"]["stops"]
        if stop["kind"] == "rest"
    )
    draft = tmp_path / "adjustment.json"
    moved_to = round(rest["at_km"] + 0.5, 1)
    draft.write_text(
        json.dumps(
            {
                "adjustments": [
                    {
                        "break_id": rest["break_id"],
                        "action": "move",
                        "at_km": moved_to,
                        "reason": "The rider rests by the river.",
                    }
                ]
            }
        )
    )
    code, adjusted = _run(capsys, "adjust-variant", str(draft), "--run", run)
    assert code == EXIT_OK, adjusted

    code, envelope = _fit(capsys, tmp_path, run, stops=[{"at_km": moved_to + 0.5, "minutes": 5}])

    assert code == EXIT_OK, envelope
    (issue,) = [i for i in envelope["issues"] if i["code"] == "move_not_carried"]
    assert issue["severity"] == "info"
    assert issue["detail"] == {"break_id": rest["break_id"], "action": "move", "at_km": moved_to}


def test_fit_stops_counts_the_stops_that_fit_the_room_in_order(capsys, tmp_path, single_day_gpx):
    run = _spare_time_run(capsys, tmp_path, single_day_gpx, AGREED)
    _, proposed = _run(capsys, "propose-stages", "--run", run)
    room = proposed["data"]["variants"][0]["spare_time"][0]["room_minutes"]
    stops = [{"at_km": 10.0 + i, "minutes": room / 2 - 1} for i in range(4)]

    _, envelope = _fit(capsys, tmp_path, run, stops=stops)

    assert envelope["data"]["fit_count"] == 2
    assert envelope["data"]["over_agreed_min"] is None


def test_fit_stops_names_its_request_and_warns_when_a_newer_one_is_saved(
    capsys, tmp_path, single_day_gpx
):
    """The room and the agreements are the proposal's request's: named, and stale once superseded."""
    run = _spare_time_run(capsys, tmp_path, single_day_gpx, AGREED)
    _, proposed = _run(capsys, "propose-stages", "--run", run)
    held = open_run(run)
    answered = held.latest_document("request-record")["path"]

    _, current = _fit(capsys, tmp_path, run, stops=[{"at_km": 10.0, "minutes": 5}])
    record = json.loads((held.path / answered).read_text(encoding="utf-8"))
    record["request"]["title"] = "Renamed"
    held.write_revision("request-record", record, directory="input")
    _, stale = _fit(capsys, tmp_path, run, stops=[{"at_km": 10.0, "minutes": 5}])

    assert current["data"]["request_record"] == answered
    assert "stages_stale" not in _issue_codes(current)
    assert _issue(stale, "stages_stale")["detail"]["stages_request"] == answered
    assert proposed["data"]["variants"][0]["spare_time"][0]["agreed"][0]["minutes"] == 20


def test_fit_stops_refuses_a_place_off_the_pass_or_outside_the_day(
    capsys, tmp_path, single_day_gpx
):
    run = _spare_time_run(capsys, tmp_path, single_day_gpx, AGREED)

    code, unknown = _fit(capsys, tmp_path, run, stops=[{"place": "node/1234", "minutes": 5}])
    assert code == EXIT_INPUT_ERROR and _issue_codes(unknown) == {"fit_stop_place_unknown"}
    code, outside = _fit(capsys, tmp_path, run, stops=[{"at_km": 70.0, "minutes": 5}])
    assert code == EXIT_INPUT_ERROR and _issue_codes(outside) == {"fit_stop_outside_the_day"}


def test_fit_stops_prices_a_place_the_pass_set_aside(capsys, tmp_path, single_day_gpx):
    """A minor kind a stop line named (D-84) is priced with its detour, as a kept place is.

    Route 2's Kolumna Maryjna, a ``historic=monument`` the rider accepted as a
    stop, is such a place; only that scenario's replay priced one before.
    """
    run = _spare_time_run(capsys, tmp_path, single_day_gpx, AGREED)
    held = open_run(run)
    pass_path = held.path / held.latest_document("places")["path"]
    document = json.loads(pass_path.read_text(encoding="utf-8"))
    column = _found(
        "Kolumna Maryjna",
        30.0,
        offset_m=300.0,
        category="attraction",
        osm_id=952,
        tags={"historic": "monument"},
    )
    document["set_aside"] = [column]
    pass_path.write_text(json.dumps(document), encoding="utf-8")

    code, envelope = _fit(capsys, tmp_path, run, stops=[{"place": "node/952", "minutes": 5}])

    assert code == EXIT_OK, envelope
    priced = envelope["data"]["stops"][0]
    assert priced["name"] == "Kolumna Maryjna" and priced["detour_min"] > 0
    assert priced["cost_min"] == round(5 + priced["detour_min"], 1)
    code, unknown = _fit(capsys, tmp_path, run, stops=[{"place": "node/953", "minutes": 5}])
    assert code == EXIT_INPUT_ERROR and _issue_codes(unknown) == {"fit_stop_place_unknown"}


def test_fit_stops_on_a_day_with_no_deadline_counts_no_fit(capsys, tmp_path, single_day_gpx):
    """No finish and no duration stated: the room is unknown, not zero (D-105)."""
    run = _staged_run(capsys, tmp_path, single_day_gpx, 60, days=1)
    _, proposed = _run(capsys, "propose-stages", "--run", run)
    _select(capsys, tmp_path, run, proposed["data"]["variants"][0]["variant_id"])

    code, envelope = _fit(capsys, tmp_path, run, stops=[{"at_km": 10.0, "minutes": 15}])

    assert code == EXIT_OK, envelope
    assert _issue(envelope, "fit_room_unknown")["detail"] == {"day": 1}
    assert envelope["data"]["fit_count"] is None
    assert envelope["data"]["spare_time"]["room_minutes"] is None
    assert envelope["data"]["total_min"] == 15
