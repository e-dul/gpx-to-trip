"""Tests for query-places."""

from __future__ import annotations

import json
from pathlib import Path

from helpers.cli_helpers import (
    _found,
    _issue_codes,
    _run,
    _searched_run,
)

from gpx_to_trip.constants.route import MAX_REPORTED_ITEMS
from gpx_to_trip.runs import open_run
from gpx_to_trip.types.result import EXIT_INPUT_ERROR, EXIT_OK


def test_query_places_lists_a_stretch_without_the_pass_read_whole(capsys, tmp_path, single_day_gpx):
    run = _searched_run(
        capsys,
        tmp_path,
        single_day_gpx,
        [
            _found("Dino", 64.7, category="supplies", osm_id=1, tags={"shop": "supermarket"}),
            _found("Wiata", 64.6, category="rest", osm_id=2, tags={"amenity": "shelter"}),
            _found("Sklep", 82.5, category="supplies", osm_id=3),
        ],
        {"supplies": 1500.0, "rest": 600.0},
    )

    code, envelope = _run(capsys, "query-places", "--run", run, "--from-km", "60", "--to-km", "70")

    assert code == EXIT_OK, envelope
    data = envelope["data"]
    assert [p["name"] for p in data["places"]] == ["Wiata", "Dino"]
    assert (data["counts"]["matched"], data["counts"]["listed"]) == (2, 2)
    # Named by its ref, as the rankings name it, beside the pair it is stored by.
    assert [p["ref"] for p in data["places"]] == ["node/2", "node/1"]
    assert "lat" not in data["places"][0]
    assert data["places_read"]["chosen"] == "newest"
    assert (data["breakdown"], data["breakdown_omitted"]) == ([], 0)
    assert "By tag" not in envelope["message"]

    # Several names in one call, a place matching any (the 2026-12-21 run looped
    # one name per call over 2, 5 and 5 names).
    code, envelope = _run(
        capsys, "query-places", "--name", "dino", "--name", "SKLEP", "--name", "nic", "--run", run
    )
    assert code == EXIT_OK, envelope
    assert [p["name"] for p in envelope["data"]["places"]] == ["Dino", "Sklep"]
    assert envelope["data"]["filters"]["names"] == ["dino", "SKLEP", "nic"]


def test_query_places_leaves_a_places_address_and_contact_to_the_worker(
    capsys, tmp_path, single_day_gpx
):
    """D-79: kept for the brief's leads, never in the planner's answer."""
    dino = _found("Dino", 64.7, category="supplies", osm_id=1, tags={"shop": "supermarket"})
    run = _searched_run(
        capsys,
        tmp_path,
        single_day_gpx,
        [{**dino, "contact": {"addr:street": "Ogrodowa", "phone": "+48 600 000 000"}}],
        {"supplies": 1500.0},
    )

    _, envelope = _run(capsys, "query-places", "--run", run, "--from-km", "60", "--to-km", "70")

    assert [p["name"] for p in envelope["data"]["places"]] == ["Dino"]
    assert "contact" not in envelope["data"]["places"][0]
    # The kind as --tag takes it, and an hour nobody mapped as unknown.
    assert envelope["data"]["places"][0]["kind"] == ["shop=supermarket"]
    assert envelope["data"]["places"][0]["opening_hours"] is None


def test_query_places_past_the_response_cap_keeps_the_cheapest_to_reach(
    capsys, tmp_path, single_day_gpx
):
    """A cut drops the farthest off the track, never the end of the stretch."""
    count = MAX_REPORTED_ITEMS + 2
    run = _searched_run(
        capsys,
        tmp_path,
        single_day_gpx,
        [
            _found(
                f"Shop {i}",
                1.0 + i,
                category="supplies",
                osm_id=i,
                offset_m=10.0 * i,
                tags={"shop": "supermarket"},
            )
            for i in range(1, count + 1)
        ],
        {"supplies": 1500.0},
    )
    run_far = _found(
        "Far off, first",
        0.5,
        category="supplies",
        osm_id=99,
        offset_m=1400.0,
        tags={"shop": "supermarket"},
    )
    places_path = Path(open_run(run).latest_document("places")["path"])
    document = json.loads((Path(run) / places_path).read_text(encoding="utf-8"))
    document["places"].append(run_far)
    (Path(run) / places_path).write_text(json.dumps(document), encoding="utf-8")

    _, envelope = _run(capsys, "query-places", "--run", run)

    data = envelope["data"]
    assert (data["counts"]["matched"], data["counts"]["listed"]) == (count + 1, MAX_REPORTED_ITEMS)
    names = [p["name"] for p in data["places"]]
    assert "Far off, first" not in names and names[0] == "Shop 1"
    # Every match is counted, the one the cut dropped included.
    assert data["breakdown"] == [{"tag": "shop=supermarket", "count": count + 1}]
    assert "By tag: shop=supermarket" in envelope["message"]
    assert [p["at_km"] for p in data["places"]] == sorted(p["at_km"] for p in data["places"])


def test_query_places_from_a_point_lists_each_places_detour(capsys, tmp_path, single_day_gpx):
    run = _searched_run(
        capsys,
        tmp_path,
        single_day_gpx,
        [
            _found("Dino", 47.97, category="supplies", osm_id=1, offset_m=690.0),
            _found("Rabat", 48.08, category="supplies", osm_id=2, offset_m=430.0),
            _found("Out of range", 52.0, category="supplies", osm_id=3, offset_m=10.0),
        ],
        {"supplies": 1500.0},
    )

    _, envelope = _run(capsys, "query-places", "--run", run, "--at-km", "48", "--within-km", "2")

    data = envelope["data"]
    assert [p["name"] for p in data["places"]] == ["Dino", "Rabat"]
    # Out and back at the flat speed, a straight line (D-86): 2 x 0.69 km / 16 km/h.
    assert [p["detour_min"] for p in data["places"]] == [5.2, 3.2]
    assert data["detour_speed_kmh"] == 16.0
    assert (data["filters"]["from_km"], data["filters"]["to_km"]) == (46.0, 50.0)


def test_query_places_refuses_a_point_and_a_stretch_together(capsys, tmp_path, single_day_gpx):
    run = _searched_run(capsys, tmp_path, single_day_gpx, [], {"supplies": 1500.0})

    _, both = _run(
        capsys,
        "query-places",
        "--run",
        run,
        "--at-km",
        "48",
        "--within-km",
        "2",
        "--from-km",
        "40",
    )
    _, alone = _run(capsys, "query-places", "--run", run, "--at-km", "48")

    assert _issue_codes(both) == {"query_point_and_stretch"}
    assert _issue_codes(alone) == {"query_point_needs_reach"}


def test_query_places_refuses_a_category_that_does_not_exist(capsys, tmp_path, single_day_gpx):
    run = _searched_run(capsys, tmp_path, single_day_gpx, [], {"supplies": 1500.0})

    code, envelope = _run(capsys, "query-places", "--run", run, "--category", "shops")

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"unknown_category"}
