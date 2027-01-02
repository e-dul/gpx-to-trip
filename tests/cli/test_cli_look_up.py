"""Tests for look-up-place, on recorded and authored answers: nothing is sent (D-100, D-123)."""

from __future__ import annotations

import json
import shutil
from collections import Counter
from pathlib import Path

import pytest
from helpers.cli_helpers import _issue_codes, _run, _write
from helpers.paths import REPO_ROOT

from gpx_to_trip.constants.network import DEFAULT_ENDPOINT
from gpx_to_trip.gpx_io import load_track
from gpx_to_trip.lookup import around_query, article_places, geosearch_url, name_query, search_url
from gpx_to_trip.overpass import status_url
from gpx_to_trip.recorded import recording, recording_name
from gpx_to_trip.runs import open_run
from gpx_to_trip.types.result import EXIT_INPUT_ERROR, EXIT_OK
from gpx_to_trip.utils.geo import TrackIndex, track_segments

TRACK = REPO_ROOT / "example" / "multi-day-alt.gpx"
RECORDINGS = REPO_ROOT / "tests" / "fixtures" / "recordings" / "multi-day-alt"
WHEN = "2027-01-01T12:00:00+00:00"
NEAR = {"lat": 50.523972, "lon": 19.522583}


@pytest.fixture(scope="module")
def index():
    return TrackIndex(load_track(str(TRACK)).points)


@pytest.fixture(scope="module")
def searched(tmp_path_factory):
    """One run with a pass of the recorded answers, copied by each test."""
    from gpx_to_trip.cli import main

    root = tmp_path_factory.mktemp("searched")
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("GPX_TO_TRIP_RECORDINGS", str(RECORDINGS))
        assert main(["new-run", "--track", str(TRACK), "--runs-dir", str(root)]) == 0
        (run,) = [path for path in root.iterdir() if (path / "manifest.json").is_file()]
        command = ["find-places-along-route", str(TRACK), "--run", str(run)]
        assert main([*command, "--query-form", "exact"]) == 0
    return run


@pytest.fixture
def run(searched, tmp_path, monkeypatch):
    """The copy, its answers the recorded ones with what a test adds (``answer``)."""
    answers = tmp_path / "answers"
    shutil.copytree(RECORDINGS, answers)
    monkeypatch.setenv("GPX_TO_TRIP_RECORDINGS", str(answers))
    copy = tmp_path / "runs" / searched.name
    shutil.copytree(searched, copy)
    # The page an empty answer is checked against before it is believed (D-20).
    key = status_url(DEFAULT_ENDPOINT)
    attempts = [{"status": 200, "body": "Rate limit: 4\n4 slots available now."}] * 4
    (answers / recording_name("status", key)).write_text(
        json.dumps(recording("status", key, attempts, WHEN, "authored"))
    )
    return str(copy)


def answer(run: str, service: str, key: str, body: dict | None, status: int = 200) -> None:
    attempt = {"status": status} if body is None else {"status": status, "body": json.dumps(body)}
    path = Path(run).parents[1] / "answers" / recording_name(service, key)
    path.write_text(json.dumps(recording(service, key, [attempt] * 4, WHEN, "authored")))


def along(name: str, index: TrackIndex) -> str:
    segments = track_segments(index.points, index.distances_m, 5000.0, 10.0)
    return name_query(name, [segment.box for segment in segments])


def mapped(name: str, osm_id: int, **tags) -> dict:
    return {"type": "node", "id": osm_id, **NEAR, "tags": {"name": name, **tags}}


def articles(*titles: str) -> dict:
    pages = {
        str(n): {"pageid": n, "index": n, "title": title, "coordinates": [NEAR]}
        for n, title in enumerate(titles, 1)
    }
    return {"query": {"pages": pages}} if pages else {"batchcomplete": ""}


def look_up(capsys, run: str, *argv: str) -> tuple[int, dict]:
    return _run(capsys, "look-up-place", *argv, "--run", run)


def passes(run: str) -> list[dict]:
    return list(open_run(run).documents("places"))


def held(run: str, ref: str) -> dict | None:
    row = open_run(run).latest_document("places")
    document = json.loads((Path(run) / row["path"]).read_text(encoding="utf-8"))
    every = [*document["places"], *document["set_aside"]]
    return next((p for p in every if f"{p['osm_type']}/{p['osm_id']}" == ref), None)


def test_an_article_the_map_calls_otherwise_becomes_a_place_of_the_run(capsys, run):
    """Okiennik Wielki, which the map calls Okiennik Skarżycki: the two answers of 2027-01-01."""
    before = json.loads((Path(run) / passes(run)[-1]["path"]).read_text(encoding="utf-8"))

    code, envelope = look_up(capsys, run, "--name", "Okiennik Wielki")

    assert code == EXIT_OK, envelope
    data = envelope["data"]
    assert (data["outcome"], data["place"]["ref"]) == ("added", "wikipedia/1834580")
    assert "Okiennik Skarżycki" in data["place"]["near_on_map"]
    assert [entry["service"] for entry in data["asked"]] == ["wikipedia", "openstreetmap"]
    assert len(passes(run)) == 2
    after = json.loads((Path(run) / passes(run)[-1]["path"]).read_text(encoding="utf-8"))
    # Nothing else of the pass moved.
    assert [p for p in after["places"] if p["osm_type"] != "wikipedia"] == before["places"]
    assert after["set_aside"] == before["set_aside"]
    for name, entry in before["categories"].items():
        # What covers a gap is told at a stored kilometre, so two carries round it apart.
        same = {key for key in entry if key != "longest_gap_covered_by"}
        if name != "attraction":
            assert {k: after["categories"][name][k] for k in same} == {k: entry[k] for k in same}
    bins = open_run(run).latest_document("route-bins")
    assert bins["derived_from"] == [passes(run)[-1]["path"]]

    # Asked again, in other words: the pass holds it, and nothing is sent or written.
    code, envelope = look_up(capsys, run, "--name", "wielki okiennik")
    assert (envelope["data"]["outcome"], envelope["data"]["asked"]) == ("held", [])
    assert len(passes(run)) == 2


@pytest.mark.parametrize("refresh", [[], ["--refresh"]])
def test_a_later_search_keeps_a_place_looked_up(capsys, run, refresh):
    look_up(capsys, run, "--name", "Okiennik Wielki")
    for number in (3, 4):
        command = ["find-places-along-route", str(TRACK), "--run", run, "--query-form", "exact"]
        code, envelope = _run(capsys, *command, *refresh)
        assert code == EXIT_OK, envelope
        assert len(passes(run)) == number
        place = held(run, "wikipedia/1834580")
        assert place is not None and round(place["at_km"], 1) == 76.2
    sources = open_run(run).latest_document("sources")["path"]
    ids = [s["id"] for s in json.loads((Path(run) / sources).read_text(encoding="utf-8"))]
    assert ids.count("lookup-attraction-wikipedia-1834580") == 1


def request_with_the_stop(capsys, run: str, tmp_path: Path) -> None:
    """A one-day request whose one stop is the rider's Okiennik Wielki."""
    line = "Okiennik Wielki 10 min"
    request = tmp_path / "request.json"
    request.write_text(
        json.dumps(
            {
                "request": {
                    "title": "Test", "track": str(TRACK), "days": 1,
                    "default_start_time": "06:00", "rider": {"avg_speed_kmh": 25.0},
                    "mandatory_stops": [line],
                },
                "stated": {
                    "default_start_time": "at six", "days": "one day",
                    "rider.avg_speed_kmh": "25 km/h",
                },
                "quotes": {"mandatory_stops": {line: ["Okiennik Wielki, 10 minutes"]}},
                "source": "test",
            }
        )
    )  # fmt: skip
    code, envelope = _run(capsys, "save-request", str(request), "--run", run)
    assert code == EXIT_OK, envelope


def read_the_line(capsys, run: str, tmp_path: Path) -> dict:
    """The line read by its name through ``apply-change``; its outcome."""
    line = "Okiennik Wielki 10 min"
    draft = tmp_path / "change.json"
    draft.write_text(
        json.dumps(
            {
                "readings": [
                    {
                        "field": "mandatory_stops", "line": line, "name": "Okiennik Wielki",
                        "category": "attraction", "kind": "attraction", "minutes": 10,
                    }
                ]
            }
        )
    )  # fmt: skip
    code, envelope = _run(capsys, "apply-change", str(draft), "--run", run)
    assert code == EXIT_OK, envelope
    stops = open_run(run).latest_document("stop-candidates")["path"]
    (candidate,) = json.loads((Path(run) / stops).read_text())["candidates"]
    return candidate["outcome"]


def test_it_is_a_stop_ranked_as_the_riders_and_briefed_to_a_worker(capsys, run, tmp_path):
    """What the place is for: named by the rider, planned, and researched.

    In the order a trip has it: the line is read, the pass lacks the name, it
    is looked up, and the same reading is matched, with no judgement asked.
    """
    request_with_the_stop(capsys, run, tmp_path)
    assert read_the_line(capsys, run, tmp_path)["resolution"] == "unresolved"
    look_up(capsys, run, "--name", "Okiennik Wielki")
    outcome = read_the_line(capsys, run, tmp_path)
    assert (outcome["resolution"], outcome["osm_type"]) == ("place", "wikipedia")
    opened = open_run(run)
    stages = json.loads((Path(run) / opened.latest_document("stages")["path"]).read_text())
    for variant in stages["variants"]:
        refs = [(s.get("placement") or {}).get("place_ref") for s in variant["days"][0]["stops"]]
        assert "wikipedia/1834580" in refs

    chosen = {
        "variant_id": stages["variants"][0]["variant_id"],
        "reason": "test", "alternatives": {},
    }  # fmt: skip
    code, envelope = _run(
        capsys, "select-variant", _write(tmp_path / "selection.json", chosen), "--run", run
    )
    assert code == EXIT_OK, envelope
    code, envelope = _run(capsys, "rank-candidates", "--run", run, "--day", "1")
    assert code == EXIT_OK, envelope
    ranking = json.loads((Path(run) / "places" / "ranking-day-1-v1.json").read_text())
    (ranked,) = [
        place
        for topic in ranking["topics"]
        for place in topic["places"]
        if place["ref"] == "wikipedia/1834580"
    ]
    assert (ranked["rank"], ranked["trigger"]) == (1, "rider")

    plan = {
        "day": 1, "from_km": 0.0, "to_km": round(stages["variants"][0]["days"][0]["end_km"], 1),
        "topics": [
            {
                "name": "sights", "worker": "research-sights", "depth": "deep",
                "claims": ["identity", "access"],
                "candidates": [{"osm_type": "wikipedia", "osm_id": 1834580}],
            }
        ],
    }  # fmt: skip
    path = _write(tmp_path / "research-plan.json", plan)
    code, envelope = _run(capsys, "save-research-plan", path, "--run", run, "--no-prefetch")
    assert code == EXIT_OK, envelope
    (brief,) = (Path(run) / "workers").glob("brief-*.json")
    (briefed,) = json.loads(brief.read_text())["candidates"]
    assert briefed["name"] == "Okiennik Wielki"
    # The map's names beside it are a lead the worker can check.
    assert "Okiennik Skarżycki" in json.dumps(briefed, ensure_ascii=False)


def test_the_object_that_links_the_article_is_the_place(capsys, run, index):
    answer(run, "prefetch", search_url("pl", "Skałka Testowa"), articles("Skałka Testowa"))
    (article,) = article_places(articles("Skałka Testowa"), "pl", index)
    linked = mapped("Inna Nazwa", 77, natural="cliff", wikipedia="pl:Skałka Testowa")
    answer(run, "overpass", around_query(article), {"elements": [linked]})

    _, envelope = look_up(capsys, run, "--name", "Skałka Testowa")

    place = envelope["data"]["place"]
    assert (place["ref"], place["name"], place["category"]) == (
        "node/77", "Inna Nazwa", "attraction",
    )  # fmt: skip


def test_an_article_the_map_could_not_be_asked_beside_is_still_the_place(capsys, run, index):
    answer(run, "prefetch", search_url("pl", "Skałka Testowa"), articles("Skałka Testowa"))
    (article,) = article_places(articles("Skałka Testowa"), "pl", index)
    answer(run, "overpass", around_query(article), None, 400)

    _, envelope = look_up(capsys, run, "--name", "Skałka Testowa")

    assert envelope["data"]["place"]["ref"] == "wikipedia/1"
    assert "lookup_failed" in _issue_codes(envelope)


def test_with_no_article_the_maps_one_object_of_the_whole_name_is_it(capsys, run, index):
    answer(run, "prefetch", search_url("pl", "Skałka Testowa"), articles())
    found = {"elements": [mapped("Skałka Testowa", 77), mapped("Pod Skałka Testowa", 78)]}
    answer(run, "overpass", along("Skałka Testowa", index), found)

    _, envelope = look_up(capsys, run, "--name", "Skałka Testowa")

    assert envelope["data"]["place"]["ref"] == "node/77"


@pytest.mark.parametrize(
    "elements",
    [
        [mapped("Skałka Testowa", 77), mapped("Testowa Skałka", 78)],
        # One alone, and only in part the name: the cave in the rock.
        [mapped("Komin w Skałka Testowa", 77)],
    ],
)
def test_several_or_a_name_in_part_is_chosen_never_taken(capsys, run, index, elements):
    answer(run, "prefetch", search_url("pl", "Skałka Testowa"), articles())
    answer(run, "overpass", along("Skałka Testowa", index), {"elements": elements})

    _, envelope = look_up(capsys, run, "--name", "Skałka Testowa")
    data = envelope["data"]
    assert (data["outcome"], data["place"], len(passes(run))) == ("choose", None, 1)
    assert [row["ref"] for row in data["options"]] == [f"node/{e['id']}" for e in elements]

    # The one meant, from what the lookup kept: nothing asked again.
    _, envelope = look_up(capsys, run, "--ref", "node/77")
    assert (envelope["data"]["outcome"], envelope["data"]["asked"]) == ("added", [])
    assert held(run, "node/77") is not None


def test_nothing_by_the_name_lists_the_articles_where_the_rider_said_it_is(capsys, run, index):
    answer(run, "prefetch", search_url("pl", "Skalka Tetsowa"), articles())
    answer(run, "overpass", along("Skalka Tetsowa", index), {"elements": []})
    point = min(zip(index.distances_m, index.points, strict=True), key=lambda e: abs(e[0] - 76000))[
        1
    ]
    near = {"query": {"geosearch": [{"pageid": 5, "title": "Skałka Testowa", **NEAR}]}}
    answer(run, "prefetch", geosearch_url("pl", point), near)

    _, envelope = look_up(capsys, run, "--name", "Skalka Tetsowa")
    assert envelope["data"]["outcome"] == "not_found"
    assert "lookup_not_found" in _issue_codes(envelope)

    _, envelope = look_up(capsys, run, "--name", "Skalka Tetsowa", "--at-km", "76")
    assert envelope["data"]["outcome"] == "choose"
    assert [row["ref"] for row in envelope["data"]["options"]] == ["wikipedia/5"]


def test_a_service_that_did_not_answer_leaves_it_unknown_not_absent(capsys, run, index):
    answer(run, "prefetch", search_url("pl", "Skałka Testowa"), None, 503)
    answer(run, "overpass", along("Skałka Testowa", index), {"elements": []})

    _, envelope = look_up(capsys, run, "--name", "Skałka Testowa")

    assert envelope["data"]["outcome"] == "unknown"
    assert _issue_codes(envelope) == {"lookup_failed"}


@pytest.mark.parametrize(
    ("argv", "code"),
    [
        (["--name", "!?"], "invalid_arguments"),
        (["--name", "Skała", "--at-km", "900"], "invalid_arguments"),
        (["--ref", "node/1", "--at-km", "5"], "invalid_arguments"),
        (["--ref", "node/1"], "lookup_option_unknown"),
    ],
)
def test_what_cannot_be_looked_up_is_refused_before_anything_is_sent(capsys, run, argv, code):
    exit_code, envelope = look_up(capsys, run, *argv)
    assert (exit_code, _issue_codes(envelope)) == (EXIT_INPUT_ERROR, {code})
    assert len(passes(run)) == 1


def test_half_a_pass_is_not_added_to(capsys, run):
    """The second group's search read the pass before the lookup and would write over it."""
    opened = open_run(run)
    row = opened.latest_document("places")
    document = json.loads((Path(run) / row["path"]).read_text(encoding="utf-8"))
    parameters = {**row["parameters"], "first_group": True}
    opened.write_document("places", document, directory="places", parameters=parameters)

    code, envelope = look_up(capsys, run, "--name", "Okiennik Wielki")

    assert (code, _issue_codes(envelope)) == (EXIT_INPUT_ERROR, {"lookup_while_searching"})


def test_a_place_set_aside_is_told_with_the_kind_research_needs(capsys, run):
    """Run 20270102T082147Z: a statue answered as held was then refused by the research plan."""
    row = open_run(run).latest_document("places")
    document = json.loads((Path(run) / row["path"]).read_text(encoding="utf-8"))
    names = Counter(p["name"] for p in [*document["places"], *document["set_aside"]])
    statue = next(
        p
        for p in document["set_aside"]
        if p["tags"].get("tourism") == "artwork" and p["name"] and names[p["name"]] == 1
    )

    code, envelope = look_up(capsys, run, "--name", statue["name"])

    assert code == EXIT_OK, envelope
    assert envelope["data"]["outcome"] == "held"
    (option,) = envelope["data"]["options"]
    assert option["set_aside"] == "artwork"
    assert "add artwork to the request's preferences.extra_categories" in envelope["message"]


def test_a_place_the_pass_keeps_is_not_told_as_set_aside(capsys, run):
    look_up(capsys, run, "--name", "Okiennik Wielki")

    _, envelope = look_up(capsys, run, "--name", "Okiennik Wielki")

    assert "set_aside" not in envelope["data"]["options"][0]
    assert "Set aside" not in envelope["message"]
