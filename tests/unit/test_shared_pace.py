"""The pace several commands keep together (D-80b): one turn for a search, the planner's first.

The processes here are real, against a server of the test's own: what two
commands do to each other is what these locks are for.
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from itertools import pairwise
from pathlib import Path

import pytest

from gpx_to_trip import shared_pace
from gpx_to_trip.constants.network import WIKIMEDIA_IN_FLIGHT, WIKIMEDIA_PER_MINUTE
from gpx_to_trip.prefetch.pace import Held, Pace
from gpx_to_trip.shared_pace import SharedPace

SEARCH = "https://pl.wikipedia.org/w/api.php?list=geosearch"
SUMMARY = "https://pl.wikipedia.org/api/rest_v1/page/summary/Zamek"


class _Clock:
    """A clock its own sleeps move, shared by the paces of one test."""

    def __init__(self) -> None:
        self.now = 1_000_000.0
        self.slept: list[float] = []

    def sleep(self, seconds: float) -> None:
        self.slept.append(round(seconds, 3))
        self.now += seconds


def _pace(root: Path, clock: _Clock, **options) -> Pace:
    """One command's pace over ``root``."""
    return Pace(
        sleep=clock.sleep,
        interval_s=1.0,
        concurrent=False,
        monotonic=lambda: clock.now,
        shared=SharedPace(root, sleep=clock.sleep, clock=lambda: clock.now),
        **options,
    )


def test_a_search_waits_the_interval_after_another_commands(tmp_path):
    clock = _Clock()
    for _ in range(2):
        with _pace(tmp_path, clock).request(SEARCH, geosearch=True):
            clock.now += 0.25
    assert clock.slept == [1.0]


def test_a_refusals_wait_holds_every_commands_requests(tmp_path):
    clock = _Clock()
    _pace(tmp_path, clock).hold(SUMMARY, 8.0)
    with _pace(tmp_path, clock).request(SUMMARY):
        pass
    assert clock.slept == [8.0]

    _pace(tmp_path, clock).hold(SUMMARY, 40.0)
    with pytest.raises(Held), _pace(tmp_path, clock).request(SUMMARY):
        pass


def test_a_busy_search_service_holds_every_commands_searches_and_no_page(tmp_path):
    clock = _Clock()
    SharedPace(tmp_path, clock=lambda: clock.now).hold(5.0, search=True)
    with _pace(tmp_path, clock).request(SUMMARY):
        pass
    assert clock.slept == []
    with _pace(tmp_path, clock).request(SEARCH, geosearch=True):
        pass
    assert clock.slept == [5.0]


def test_the_minutes_requests_are_counted_over_every_command(tmp_path):
    clock = _Clock()
    for _ in range(WIKIMEDIA_PER_MINUTE):
        with _pace(tmp_path, clock).request(SUMMARY):
            pass
    assert clock.slept == []
    with _pace(tmp_path, clock).request(SUMMARY):
        pass
    assert clock.slept == [60.0]


def test_a_wait_from_ahead_of_the_clock_is_dropped(tmp_path):
    """The clock was set back an hour since: no command waits that hour."""
    clock = _Clock()
    pace = _pace(tmp_path, clock)
    with pace.request(SEARCH, geosearch=True):
        pass
    pace.hold(SUMMARY, 10.0)
    clock.now -= 3600.0
    with _pace(tmp_path, clock).request(SEARCH, geosearch=True):
        pass
    assert clock.slept == []


@pytest.mark.parametrize("text", ["", "{", "[]", '{"starts": 3}', '{"held": [1]}'])
def test_a_damaged_state_reads_as_empty(tmp_path, text):
    (tmp_path / "pace.json").write_text(text, encoding="utf-8")
    clock = _Clock()
    with _pace(tmp_path, clock).request(SEARCH, geosearch=True):
        pass
    assert clock.slept == []
    assert json.loads((tmp_path / "pace.json").read_text("utf-8"))["starts"] == [clock.now]


def _unwritable(tmp_path: Path, monkeypatch) -> Path:
    (tmp_path / "file").write_text("", encoding="utf-8")
    return tmp_path / "file"


def _no_locks(tmp_path: Path, monkeypatch) -> Path:
    monkeypatch.setattr(shared_pace, "fcntl", None)
    return tmp_path


@pytest.mark.parametrize("broken", [_unwritable, _no_locks])
def test_where_it_cannot_be_shared_a_command_keeps_its_own_pace_and_says_why(
    tmp_path, monkeypatch, broken
):
    clock = _Clock()
    pace = _pace(broken(tmp_path, monkeypatch), clock)
    with pace.ahead():
        for _ in range(2):
            with pace.request(SEARCH, geosearch=True):
                pass
    assert pace.alone
    assert clock.slept == [1.0]


def test_an_error_of_the_request_itself_is_its_callers_and_ends_the_turn(tmp_path):
    clock = _Clock()
    pace = _pace(tmp_path, clock)
    with pytest.raises(ConnectionError), pace.request(SEARCH, geosearch=True):
        raise ConnectionError("lost")
    assert pace.alone is None
    with _pace(tmp_path, clock).request(SEARCH, geosearch=True):
        pass


def test_a_websites_request_takes_no_shared_turn(tmp_path):
    with _pace(tmp_path / "pace", _Clock()).request("https://example.org/"):
        pass
    assert not (tmp_path / "pace").exists()


# --- Two real commands ------------------------------------------------------------------

_COMMAND = """
import json, sys, time, urllib.request
from gpx_to_trip.constants.network import TTL_GEOSEARCH
from gpx_to_trip.models.ranking import RankedPlace
from gpx_to_trip.prefetch.fetch import prefetch_all
from gpx_to_trip.response_cache import FileCache
from gpx_to_trip.shared_pace import SharedPace

root, port, name, waits, interval, lats = sys.argv[1:7]

def transport(url, timeout):
    asked = f"http://127.0.0.1:{port}/{name}?" + url.partition("?")[2]
    with urllib.request.urlopen(asked, timeout=timeout) as response:
        return response.status, "application/json", response.read().decode()

def place(lat):
    return RankedPlace(
        ref=f"node/{int(lat)}", osm_type="node", osm_id=int(lat), name="Zamek", at_km=1.0,
        offset_m=0.0, lat=float(lat), lon=16.0, categories=["attraction"],
    )

from gpx_to_trip.prefetch import fetch
fetch.MIN_INTERVAL_S = float(interval)
done = prefetch_all(
    [place(lat) for lat in lats.split(",")], lang="pl", transport=transport, concurrent=True,
    geosearch={f"node/{lat}" for lat in lats.split(",")},
    cache=FileCache(root + "/wikipedia", ttl=TTL_GEOSEARCH), shared=SharedPace(root + "/pace"),
    planner_waits=waits == "planner",
)
print(json.dumps({"alone": done.pace_alone, "made": done.searches_made,
                  "outcomes": [g.outcome for g in done.geosearches]}))
"""


class _Server:
    """Answers every search after ``takes_s`` and keeps who asked, when, and for how long."""

    def __init__(self, takes_s: float) -> None:
        self.asked: list[tuple[str, float, float, str]] = []
        self.first = threading.Event()
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                started = time.monotonic()
                owner.first.set()
                time.sleep(takes_s)
                name, _, query = self.path[1:].partition("?")
                owner.asked.append((name, started, time.monotonic(), query))
                body = b'{"query": {"geosearch": []}}'
                try:
                    self.send_response(200)
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                except OSError:
                    pass  # The command was killed.

            def log_message(self, *args) -> None:
                pass

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self._server.server_address[1]
        threading.Thread(target=self._server.serve_forever, daemon=True).start()

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()

    def spans(self) -> list[tuple[str, float, float, str]]:
        return sorted(self.asked, key=lambda row: row[1])


@pytest.fixture
def server():
    made = []

    def start(takes_s: float) -> _Server:
        made.append(_Server(takes_s))
        return made[-1]

    yield start
    for one in made:
        one.close()


def _command(root: Path, server: _Server, name: str, waits: str, lats: str, interval=0.1):
    return subprocess.Popen(
        [sys.executable, "-c", _COMMAND, str(root), str(server.port), name, waits]
        + [str(interval), lats],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )


def _ended(process: subprocess.Popen) -> dict:
    out, err = process.communicate(timeout=30)
    assert process.returncode == 0, err
    return json.loads(out)


def test_two_commands_send_one_search_at_a_time_an_interval_apart(tmp_path, server):
    asked = server(0.1)
    both = [
        _command(tmp_path, asked, "a", "planner", "10,11,12"),
        _command(tmp_path, asked, "b", "planner", "20,21,22"),
    ]
    for process in both:
        assert _ended(process) == {"alone": None, "made": 3, "outcomes": ["empty"] * 3}
    spans = asked.spans()
    assert {name for name, *_ in spans} == {"a", "b"} and len(spans) == 6
    for (_, _, ended, _), (_, started, _, _) in pairwise(spans):
        # The server sees an end just before the command does, never after.
        assert started - ended >= 0.1


def test_the_planners_searches_go_before_the_backgrounds_that_are_not_sent(tmp_path, server):
    asked = server(0.3)
    behind = _command(tmp_path, asked, "behind", "background", "10,11,12,13,14,15,16,17")
    assert asked.first.wait(20)
    ahead = _command(tmp_path, asked, "ahead", "planner", "20,21,22")
    _ended(ahead)
    _ended(behind)
    names = [name for name, *_ in asked.spans()]
    at = names.index("ahead")
    # Once its first is sent, none of the background's goes between; the rest follow.
    assert names[at : at + 3] == ["ahead"] * 3
    assert names.count("behind") == 8 and names[-1] == "behind"


def test_a_place_both_commands_want_is_sent_once(tmp_path, server):
    asked = server(0.3)
    both = [
        _command(tmp_path, asked, "a", "planner", "10,11"),
        _command(tmp_path, asked, "b", "planner", "10,11"),
    ]
    ended = [_ended(process) for process in both]
    assert [e["outcomes"] for e in ended] == [["empty", "empty"]] * 2
    assert sum(e["made"] for e in ended) == len(asked.asked) == 2


def test_a_command_killed_in_its_turn_holds_no_other_back(tmp_path, server):
    asked = server(1.0)
    killed = _command(tmp_path, asked, "killed", "planner", "10,11")
    assert asked.first.wait(20)
    os.kill(killed.pid, signal.SIGKILL)
    killed.communicate(timeout=10)
    assert _ended(_command(tmp_path, asked, "other", "background", "20"))["made"] == 1


def test_at_most_three_requests_are_in_flight_over_every_command(tmp_path):
    """Threads stand for commands: each takes its lock on a descriptor of its own."""
    lock = threading.Lock()
    now = most = 0

    def ask() -> None:
        nonlocal now, most
        pace = Pace(sleep=time.sleep, interval_s=0.0, concurrent=True, shared=SharedPace(tmp_path))
        with pace.request(SUMMARY):
            with lock:
                now += 1
                most = max(most, now)
            time.sleep(0.05)
            with lock:
                now -= 1

    threads = [threading.Thread(target=ask) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(20)
    assert most == WIKIMEDIA_IN_FLIGHT
