"""The short view a command prints by default, and the whole data behind it."""

from __future__ import annotations

import json
from pathlib import Path

from gpx_to_trip.cli import main
from gpx_to_trip.cli.short import SHAPES, short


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
    data = {
        "topics": [
            {
                "worker": "research-sights",
                "entries": [
                    {"ref": "node/1", "name": "A", "rank": 1, "at_km": 2.0, "offset_m": 5.0},
                    {"ref": "node/2", "name": "B", "rank": 2, "at_km": 3.0, "categories": ["x"]},
                ],
            }
        ]
    }
    view = short("query-ranking", data, None)
    assert view["topics"][0]["entries"] == [
        {"ref": "node/1", "name": "A", "rank": 1, "at_km": 2.0},
        {"ref": "node/2", "name": "B", "rank": 2, "at_km": 3.0},
    ]
    assert view["omitted"] == [
        "topics.*.entries.*.offset_m",
        "topics.*.entries.*.categories",
    ]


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
    data = {key: 1 for key in ("path", "version", "request", "stated", "stop_lines", "note")}
    view = short("save-request", data, Path("/nowhere"))
    assert set(view) == {"path", "version", "stop_lines", "note", "omitted"}
    assert view["omitted"] == ["request", "stated"]


def test_every_shape_names_a_registered_command(capsys):
    from gpx_to_trip.cli.app import COMMAND_GROUPS

    commands = {command for _, group in COMMAND_GROUPS for command in group}
    assert set(SHAPES) <= commands
