"""The short view a command prints by default, and the whole data behind it."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from gpx_to_trip.cli import main
from gpx_to_trip.cli.parsing import FieldPathError, project
from gpx_to_trip.cli.short import SHAPES, short, widened


def _printed(capsys, *argv: str, full: bool = False) -> dict:
    main(list(argv), full=full)
    return json.loads(capsys.readouterr().out)


def test_the_default_leaves_out_what_the_next_step_does_not_read(capsys, scratch_run):
    track = "example/single-day.gpx"
    default = _printed(capsys, "inspect-route", track, "--run", scratch_run)
    assert "bins" not in default["data"]["profile"]
    assert default["data"]["omitted"] == ["profile.bins"]
    # The full-resolution profile's file, which the plan names, stays.
    assert default["data"]["profile"]["detail"]
    # --field reads the whole data, the omitted paths included.
    bins = _printed(capsys, "inspect-route", track, "--run", scratch_run, "--field", "profile.bins")
    assert bins["data"]["profile.bins"]
    whole = _printed(capsys, "inspect-route", track, "--run", scratch_run, full=True)
    assert "bins" in whole["data"]["profile"] and "omitted" not in whole["data"]
    # The envelope is the call's whatever the view.
    assert default["message"] == whole["message"] and default["issues"] == whole["issues"]


def test_a_read_record_is_its_path_and_a_path_in_the_run_is_relative(tmp_path):
    run = tmp_path / "runs" / "r"
    data = {
        "path": f"{run}/workers/merged-candidates-v1.json",
        "version": 1,
        "places_read": {
            "path": f"{run}/places/places-001.json",
            "chosen": "newest",
            "parameters": {"endpoint": "https://example.org"},
        },
        "outside": "/elsewhere/file.json",
        "candidates": 8,
    }
    view = short("merge-research", data, run)
    assert view == {
        "path": "workers/merged-candidates-v1.json",
        "version": 1,
        "places_read": "places/places-001.json",
        "outside": "/elsewhere/file.json",
        "candidates": 8,
        "omitted": ["places_read.chosen", "places_read.parameters"],
    }
    # The view is a copy: the data --field reads is unchanged.
    assert data["places_read"]["parameters"] == {"endpoint": "https://example.org"}
    assert short("merge-research", data, None)["path"] == data["path"]


def test_a_command_with_nothing_to_cut_prints_its_data_with_no_omitted_list():
    assert short("select-variant", {"variant_id": "a", "day_count": 2}, None) == {
        "variant_id": "a",
        "day_count": 2,
    }
    assert short("schema", ["not", "an", "object"], None) == ["not", "an", "object"]


def test_items_keep_only_the_named_keys_and_the_cut_keys_are_named_once():
    record = {"path": "places/ranking-day-1-v1.json", "kind": "ranking", "version": 1}
    data = {
        "days": [
            {
                "day": 1,
                "ranking_read": record,
                "topics": [
                    {
                        "worker": "research-sights",
                        "places": [
                            {
                                "ref": "node/1",
                                "name": "A",
                                "rank": 1,
                                "at_km": 2.0,
                                "offset_m": 5.0,
                            },
                            {
                                "ref": "node/2",
                                "name": "B",
                                "rank": 2,
                                "at_km": 3.0,
                                "categories": ["x"],
                            },
                        ],
                    }
                ],
            },
            {"day": 2, "ranking_read": {**record, "path": "places/ranking-day-2-v1.json"}},
        ]
    }
    view = short("query-ranking", data, None)
    assert view["days"][0]["topics"][0]["places"] == [
        {"ref": "node/1", "name": "A", "rank": 1, "at_km": 2.0, "offset_m": 5.0},
        {"ref": "node/2", "name": "B", "rank": 2, "at_km": 3.0},
    ]
    # A day's record of the ranking it read shrinks to its path, as at the top.
    assert [d["ranking_read"] for d in view["days"]] == [
        "places/ranking-day-1-v1.json",
        "places/ranking-day-2-v1.json",
    ]
    assert view["omitted"] == [
        "days.*.ranking_read.kind",
        "days.*.ranking_read.version",
        "days.*.topics.*.places.*.categories",
    ]


@pytest.mark.parametrize(
    ("filters", "says_why"),
    [
        ({"names": [], "refs": []}, False),
        ({"names": ["zamek"], "refs": []}, True),
        ({"names": [], "refs": ["node/1"]}, True),
    ],
)
def test_a_ranking_says_where_a_place_stands_only_when_asked_for_it(filters, says_why):
    """Every place of a page of the order is ranked; a sight keeps what the rider is shown."""
    shown = {
        "ref": "node/1",
        "name": "A",
        "rank": 1,
        "at_km": 2.0,
        "offset_m": 5.0,
        "trigger": "spread",
        "first_line": "A castle.",
        "alternative": {"ref": "node/2", "name": "B", "at_km": 2.5, "first_line": None},
        "cluster_places": [{"ref": "node/3", "name": "C", "at_km": 2.1, "first_line": "A gate."}],
        "cluster_more": 2,
    }
    looked_up = {"standing": "ranked", "represented_by": None}
    cut = {"categories": ["attraction"], "cluster": "c1", "cut": None}
    place = {**shown, **looked_up, **cut}
    data = {"filters": filters, "days": [{"day": 1, "topics": [{"places": [place]}]}]}

    view = short("query-ranking", data, None)

    (row,) = view["days"][0]["topics"][0]["places"]
    assert row == ({**shown, **looked_up} if says_why else shown)
    left_out = {path.rsplit(".", 1)[1] for path in view["omitted"]}
    assert left_out == set(cut) | (set() if says_why else set(looked_up))


def test_a_place_query_prints_what_callers_asked_for():
    place = {
        "ref": "node/1",
        "name": "Dino",
        "category": "supplies",
        "kind": ["shop=supermarket"],
        "at_km": 2.0,
        "offset_m": 5.0,
        "detour_min": 0.1,
        "opening_hours": None,
    }
    whole = {**place, "osm_type": "node", "osm_id": 1, "tags": {"shop": "supermarket"}}
    view = short("query-places", {"places": [whole], "source_ids": {}}, None)
    assert view["places"] == [place]
    assert set(view["omitted"]) == {
        "source_ids",
        "places.*.osm_type",
        "places.*.osm_id",
        "places.*.tags",
    }


def test_a_stage_query_leaves_out_each_days_settlements_and_keeps_a_stops_own():
    day = {"day": 1, "settlements": [{"names": ["A"]}], "stops": [{"settlements": ["A"]}]}
    view = short("query-stages", {"variant": {"days": [day]}}, None)
    assert view["variant"]["days"] == [{"day": 1, "stops": [{"settlements": ["A"]}]}]
    assert view["omitted"] == ["variant.days.*.settlements"]


def test_a_proposal_prints_each_variant_as_a_row_per_day():
    """What selecting a variant reads; the rest is query-stages' (D-02e, D-94)."""
    stop = {"name": "Zamek", "arrival": "12:00", "minutes": 15.0}
    data = {
        "stages_read": {"path": "stages/stages-v3.json", "kind": "stages"},
        "variants": [
            {
                "variant_id": "2d",
                "area_based": False,
                "day_count": 2,
                "meets_hard_limits": True,
                "boundaries_km": [60.0],
                "readings": [{"reading": "stop", "day": 1, "rider_stop": True}],
                "spare_time": [{"day": 1, "outcome": "ask"}, {"day": 2, "outcome": "none"}],
                "days": [
                    {
                        "day": 1,
                        "start_km": 0.0,
                        "end_km": 60.0,
                        "distance_km": 60.0,
                        "ascent_m": 500.0,
                        "finish_time": "16:00",
                        "night": "Olkusz",
                        "daylight": {"sunset": "20:55"},
                        "issues": [{"code": "break_absorbed_by_rider_stop", "message": "…"}],
                        "stops": [stop, stop],
                    },
                    {"day": 2, "start_km": 60.0, "night": None, "stops": []},
                ],
            }
        ],
    }

    view = short("propose-stages", data, None)

    (variant,) = view["variants"]
    assert variant["readings"] == data["variants"][0]["readings"]
    assert "spare_time" not in variant and "boundaries_km" not in variant
    assert variant["days"] == [
        {
            "day": 1,
            "start_km": 0.0,
            "end_km": 60.0,
            "distance_km": 60.0,
            "ascent_m": 500.0,
            "finish_time": "16:00",
            "night": "Olkusz",
            "spare_time_outcome": "ask",
            "issue_codes": ["break_absorbed_by_rider_stop"],
            "counts": {"stops": 2},
        },
        {
            "day": 2,
            "start_km": 60.0,
            "night": None,
            "spare_time_outcome": "none",
            "issue_codes": [],
            "counts": {"stops": 0},
        },
    ]
    assert view["stages_read"] == "stages/stages-v3.json"
    assert view["omitted"] == [
        "stages_read.kind",
        "variants.*.days.*.daylight",
        "variants.*.days.*.issues",
        "variants.*.days.*.stops",
        "variants.*.boundaries_km",
        "variants.*.spare_time",
    ]
    # The data --field reads is unchanged.
    assert len(data["variants"][0]["days"][0]["stops"]) == 2


def test_a_position_outcome_counts_its_options_and_an_unresolved_one_lists_them():
    considered = [{"name": "X"}, {"name": "Y"}]
    data = {
        "candidates": [
            {"outcome": {"resolution": "position", "at_km": 3.0, "considered": considered}},
            {"outcome": {"resolution": "unresolved", "considered": considered}},
        ]
    }
    view = short("resolve-stops", data, None)
    position, unresolved = (c["outcome"] for c in view["candidates"])
    assert position == {"resolution": "position", "at_km": 3.0, "considered_count": 2}
    assert unresolved["considered"] == considered
    assert view["omitted"] == ["candidates.*.outcome.considered"]


def test_validation_shows_what_warns_or_fails_and_counts_what_passed():
    checks = [
        {"check": "a", "outcome": "pass"},
        {"check": "b", "outcome": "warn"},
        {"check": "c", "outcome": "pass"},
        {"check": "d", "outcome": "fail"},
    ]
    view = short("validate-plan", {"checks": checks}, None)
    assert [check["check"] for check in view["checks"]] == ["b", "d"]
    assert view["checks_passed"] == 2 and view["omitted"] == ["checks"]


def test_the_stages_pacing_is_the_buffer_applied_and_its_source():
    pacing = {
        "model": "a",
        "buffer_h": 0.25,
        "sources": {"buffer_h": "request", "flat_speed_kmh": "default"},
    }
    view = short("propose-stages", {"pacing": pacing, "route_bins": {}, "variants": []}, None)
    assert view["pacing"] == {"buffer_h": 0.25, "sources": {"buffer_h": "request"}}
    assert set(view["omitted"]) == {"route_bins", "pacing.model", "pacing.sources.flat_speed_kmh"}


def test_a_request_save_prints_what_the_next_step_reads():
    data = {
        key: 1
        for key in ("path", "version", "start_date_text", "request", "stated", "stop_lines", "note")
    }
    view = short("save-request", data, Path("/nowhere"))
    assert set(view) == {"path", "version", "start_date_text", "stop_lines", "note", "omitted"}
    assert view["omitted"] == ["request", "stated"]


def test_every_shape_names_a_registered_command(capsys):
    from gpx_to_trip.cli.app import COMMAND_GROUPS

    commands = {command for _, group in COMMAND_GROUPS for command in group}
    assert set(SHAPES) <= commands


def _read(command: str, data: dict, *paths: str) -> dict:
    """What ``--field`` returns for ``paths`` on ``data`` (cli.app._viewed)."""
    projected, _ = project(widened(data, short(command, data, None)), list(paths))
    return projected


def test_field_reads_every_key_the_short_view_adds():
    """Five keys the views add, each refused field_unknown before (D-02e)."""
    considered = [{"name": "X"}, {"name": "Y"}]
    data = {"candidates": [{"outcome": {"resolution": "position", "considered": considered}}]}
    for command in ("resolve-stops", "save-stop-candidates", "settle-stop"):
        assert _read(command, data, "candidates.*.outcome.considered_count") == {
            "candidates": [{"outcome.considered_count": 2}]
        }
    # The data wins where both hold a key: the options the view cut still read.
    assert _read("resolve-stops", data, "candidates.0.outcome.considered") == {
        "candidates.0.outcome.considered": considered
    }

    day = {"day": 1, "issues": [{"code": "c"}], "stops": [{}, {}]}
    proposal = {
        "variants": [
            {"variant_id": "1d", "spare_time": [{"day": 1, "outcome": "ask"}], "days": [day]}
        ]
    }
    read = _read(
        "propose-stages",
        proposal,
        "variants.*.days.*.spare_time_outcome",
        "variants.*.days.*.issue_codes",
        "variants.*.days.*.counts.stops",
        "variants.*.days.*.stops",
    )
    (row,) = read["variants"][0]["days"]
    assert row == {
        "spare_time_outcome": "ask",
        "issue_codes": ["c"],
        "counts.stops": 2,
        "stops": [{}, {}],
    }


def test_a_list_the_view_shortened_reads_whole_and_a_path_neither_holds_is_refused():
    checks = [{"check": "a", "outcome": "pass"}, {"check": "b", "outcome": "warn"}]
    read = _read("validate-plan", {"checks": checks}, "checks_passed", "checks.*.check")
    assert read == {"checks_passed": 1, "checks": [{"check": "a"}, {"check": "b"}]}
    with pytest.raises(FieldPathError):
        _read("validate-plan", {"checks": checks}, "checks_failed")


def test_validation_answers_field_checks_passed(capsys, tmp_path):
    """A refusal a planner met (20261223T170138Z, seq 84), through main (D-02e)."""
    from helpers.cli_helpers import _sound_plan

    plan = tmp_path / "plan.json"
    plan.write_text(_sound_plan().model_dump_json(), encoding="utf-8")
    default = _printed(capsys, "validate-plan", str(plan))
    read = _printed(capsys, "validate-plan", str(plan), "--field", "checks_passed")
    assert read["data"] == {"checks_passed": default["data"]["checks_passed"]}
    refused = _printed(capsys, "validate-plan", str(plan), "--field", "checks_failed")
    assert "field_unknown" in {issue["code"] for issue in refused["issues"]}


def test_schema_prints_its_outline_and_reads_the_schema_whole_by_field(capsys):
    """Planners guessed `$defs` class names from the example's paths (D-92)."""
    default = _printed(capsys, "schema", "--model", "request-record")
    described = default["data"]["models"]["request-record"]
    assert "request.limits: DailyLimits" in described["outline"]
    assert "schema" not in described
    assert default["data"]["omitted"] == ["models.request-record.schema"]
    path = "models.request-record.schema.$defs.DailyLimits"
    limits = _printed(capsys, "schema", "--model", "request-record", "--field", path)
    assert limits["data"][path]["properties"]["max_distance_km"]
