"""scripts/inspect/look_up.py: what it would send is printed, and sent only when told to."""

from __future__ import annotations

import json
import urllib.error

import pytest
from helpers.cli_helpers import _run_with_places

from gpx_to_trip_tools import look_up
from gpx_to_trip_tools.asking import Asker

SUMMARY = json.dumps({"title": "Zamek", "extract": "Ruiny zamku."})
NEAR = json.dumps({"query": {"geosearch": [{"title": "Pałac w Dolinie", "dist": 12.0}]}})


@pytest.fixture
def run(capsys, tmp_path):
    return _run_with_places(capsys, tmp_path)


def _asker(asked: list[str], refuse: bool = False, elements: list | None = None) -> Asker:
    def get(url, timeout):
        asked.append(url)
        if refuse:
            raise urllib.error.HTTPError(url, 429, "Too Many", None, None)
        return 200, "application/json", NEAR if "geosearch" in url else SUMMARY

    def post(endpoint, query):
        asked.append(query)
        return json.dumps({"elements": elements or []})

    return Asker(get, post, lambda url: "Rate limit: 4", sleep=lambda s: None)


def _never() -> Asker:
    def sent(*args):
        raise AssertionError("a request was sent")

    return Asker(sent, sent, sent, sleep=lambda s: None)


def test_without_send_the_requests_are_counted_by_kind_and_none_is_sent(capsys, tmp_path, run):
    out = tmp_path / "out"
    argv = ["--service", "wikipedia", "--run", run, "--out", str(out), "zamek", "node/12"]
    assert look_up.main([*argv, "node/14"], _never()) == 0
    said = capsys.readouterr().out
    assert "2 requests to send (1 wikipedia, 1 geosearch), and up to 1 more" in said
    assert "1 historic=castle" in said and "1 tourism=viewpoint" in said
    assert "node/14 (no name) [tourism=viewpoint]: nothing to ask" in said
    assert not out.exists()


def test_an_answer_is_kept_and_not_asked_for_again(capsys, tmp_path, run):
    argv = ["--service", "wikipedia", "--run", run, "--out", str(tmp_path / "out"), "--send"]
    asked: list[str] = []
    assert look_up.main([*argv, "Zamek", "Pałac"], _asker(asked)) == 0
    assert len(asked) == 2  # a summary; a search whose article the name rule leaves
    said = capsys.readouterr().out
    assert "Zamek: Ruiny zamku." in said
    assert "no article matched; near it: Pałac w Dolinie" in said
    assert look_up.main([*argv, "Zamek", "Pałac"], _never()) == 0
    assert "Zamek: Ruiny zamku." in capsys.readouterr().out


def test_the_second_refusal_ends_it_and_the_same_command_goes_on(capsys, tmp_path, run):
    out = tmp_path / "out"
    argv = ["--service", "wikipedia", "--run", run, "--out", str(out), "--send", "Zamek", "Pałac"]
    asked: list[str] = []
    assert look_up.main(argv, _asker(asked, refuse=True)) == 2
    said = capsys.readouterr().err
    assert len(asked) == 2 and "stopped" in said and "2 left" in said
    assert list(out.iterdir()) == []
    assert look_up.main(argv, _asker(asked := [])) == 0
    assert len(asked) == 2


def test_overpass_is_asked_once_for_ids_and_escaped_names(capsys, tmp_path, run):
    argv = ["--service", "overpass", "--run", run, "--out", str(tmp_path / "out"), "--send"]
    asked: list[str] = []
    found = [{"type": "way", "id": 4, "center": {"lat": 1.0, "lon": 2.0}, "tags": {"name": "X"}}]
    asker = _asker(asked, elements=found)
    assert look_up.main([*argv, 'Skała "X"](1);', "way/4", "way/5"], asker) == 0
    (query,) = asked
    assert 'nwr["name"="Skała \\"X\\"](1);"](' in query and "way(id:4,5);" in query
    assert "way/4 1.0,2.0 name=X" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("argv", "why"),
    [
        (["--service", "overpass", "Zamek"], "needs --run"),
        (["--service", "wikipedia", "node/11"], "give --run"),
        (["--service", "overpass"], "no place given"),
    ],
)
def test_an_input_that_cannot_be_asked_sends_nothing(capsys, argv, why):
    assert look_up.main([*argv, "--send"], _never()) == 1
    assert why in capsys.readouterr().err


def test_a_place_the_run_lacks_is_refused_and_a_file_holds_places(capsys, tmp_path, run):
    file = tmp_path / "places"
    file.write_text("# sights\nZamek\n\nNowhere  # not there\n")
    argv = ["--service", "wikipedia", "--run", run, "--file", str(file), "--send"]
    assert look_up.main(argv, _never()) == 1
    assert "not in the run's places: Nowhere" in capsys.readouterr().err
