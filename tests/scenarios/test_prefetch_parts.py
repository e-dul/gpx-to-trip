"""A day's prefetch in its two parts beside the same day's in one call, on a recorded ranking (D-80c).

One scenario replayed to its first prefetch: the replay makes it in one call,
and a copy of the run as it stood before makes it in the picks' part and the
alternatives'.
"""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

import pytest
from helpers.cli_helpers import _run
from helpers.paths import FIXTURES

from gpx_to_trip.prefetch import fetch, pace
from gpx_to_trip_tools import replay_scenario

SCENARIO = FIXTURES / "scenarios" / "multi-day"


@pytest.fixture(scope="module")
def prefetched(tmp_path_factory):
    """The run after one call, the run before it, and the recordings both read."""
    script = json.loads((SCENARIO / "script.json").read_text(encoding="utf-8"))
    seq = next(s["seq"] for s in script["steps"] if s["command"] == "prefetch-references")
    work = tmp_path_factory.mktemp("parts")
    copies: list[Path] = []
    read: list[str] = []

    def keep(step: int, run: Path) -> None:
        if step == seq:
            copies.append(work / "before" / run.name)
            shutil.copytree(run, copies[0])
            read.append(os.environ["GPX_TO_TRIP_RECORDINGS"])

    replayed = replay_scenario.replay(SCENARIO, work / "whole", until=seq, before=keep)
    return replayed.run, copies[0], Path(read[0])


@pytest.fixture
def offline(monkeypatch):
    def refused(*args, **kwargs):
        raise AssertionError("a request was sent")

    monkeypatch.setattr(fetch.urllib.request, "urlopen", refused)


def _found(run: Path) -> tuple[list, list]:
    """What the run's prefetches hold, each page and search without its time or its number."""
    calls = [json.loads(p.read_text("utf-8")) for p in run.glob("workers/prefetch-*.json")]
    pages = [
        (e["candidate_ref"], e["kind"], e["url"], e["ok"], e["first_line"], e["found_by"])
        for call in calls
        for e in call["fetched"]
    ]
    searches = [
        (g["candidate_ref"], g["outcome"], g["title"]) for c in calls for g in c["geosearches"]
    ]
    return sorted(pages, key=str), sorted(searches, key=str)


def _shown(capsys, run: Path) -> list:
    """The sights as the planner reads them, the alternatives beside them."""
    _, envelope = _run(capsys, "query-ranking", "--topic", "research-sights", "--run", str(run))
    return envelope["data"]["days"][0]["topics"][0]["places"]


def test_the_two_parts_hold_what_one_call_holds(prefetched, tmp_path, capsys, monkeypatch, offline):
    whole, before, recordings = prefetched
    parts = tmp_path / before.name
    shutil.copytree(before, parts)
    monkeypatch.setenv("GPX_TO_TRIP_RECORDINGS", str(recordings))

    _, picks = _run(capsys, "prefetch-references", "--part", "picks", "--run", str(parts))
    waiting = [p["alternative"] for p in _shown(capsys, parts) if p["alternative"]]
    _run(capsys, "prefetch-references", "--part", "alternatives", "--run", str(parts))

    left = picks["data"]["alternatives_left"]
    assert left > 1
    assert sum(a["article_search"] is None for a in waiting) >= left
    assert _found(parts) == _found(whole)
    assert _shown(capsys, parts) == _shown(capsys, whole)


def test_an_alternative_whose_search_is_refused_reads_as_failed_until_it_is_answered(
    prefetched, tmp_path, capsys, monkeypatch, offline
):
    whole, before, recordings = prefetched
    parts = tmp_path / before.name
    shutil.copytree(before, parts)
    busy = tmp_path / "busy"
    shutil.copytree(recordings, busy)
    for path in busy.glob("prefetch-*.json"):
        recording = json.loads(path.read_text(encoding="utf-8"))
        if "list=geosearch" in recording["key"]:
            # Refused, and again on its retry.
            recording["attempts"] = [{"status": 503, "reason": "Service Unavailable"}] * 2
            path.write_text(json.dumps(recording), encoding="utf-8")

    def ended() -> list[str | None]:
        return [
            p["alternative"]["article_search"] for p in _shown(capsys, parts) if p["alternative"]
        ]

    monkeypatch.setenv("GPX_TO_TRIP_RECORDINGS", str(recordings))
    _run(capsys, "prefetch-references", "--part", "picks", "--run", str(parts))
    monkeypatch.setenv("GPX_TO_TRIP_RECORDINGS", str(busy))
    _, refused = _run(capsys, "prefetch-references", "--part", "alternatives", "--run", str(parts))
    assert refused["status"] == "warning"
    assert "failed" in ended() and not {"found", "none"} & set(ended())

    monkeypatch.setenv("GPX_TO_TRIP_RECORDINGS", str(recordings))
    _run(capsys, "prefetch-references", "--part", "alternatives", "--run", str(parts))
    assert "failed" not in ended()
    assert _shown(capsys, parts) == _shown(capsys, whole)


@pytest.fixture
def served(prefetched, monkeypatch):
    """Wikipedia and the websites answered from the recordings as a live server would, the cache on.

    Unlike a replay, which has no cache. Returns what was asked, and a set to
    fill with what the search service then refuses.
    """
    answers = {}
    for path in prefetched[2].glob("prefetch-*.json"):
        recording = json.loads(path.read_text(encoding="utf-8"))
        answers[recording["key"]] = recording["attempts"][-1]
    asked: list[str] = []
    busy: set[str] = set()

    def transport(url: str, timeout_s: float):
        asked.append(url)
        if "geosearch" in busy and "list=geosearch" in url:
            return 503, "", ""
        answer = answers[url]
        if "body" not in answer:
            raise OSError(answer.get("reason") or "lost")
        return answer["status"], answer.get("content_type", "text/html"), answer["body"]

    monkeypatch.delenv("GPX_TO_TRIP_RECORDINGS", raising=False)
    monkeypatch.setenv("GPX_TO_TRIP_CONTACT", "tests@example.org")
    monkeypatch.setattr(fetch, "http_get", transport)
    monkeypatch.setattr(fetch, "MIN_INTERVAL_S", 0.0)
    monkeypatch.setattr(pace, "_RETRY_DEFAULT_S", 0.0)
    return asked, busy


@pytest.mark.parametrize("refused", [False, True], ids=["answered", "refused"])
def test_a_prefetch_after_an_early_search_holds_what_it_holds_without_one(
    prefetched, tmp_path, capsys, served, refused
):
    """Answered early, no search is left to send; refused early, the prefetch asks again."""
    whole, before, _ = prefetched
    run = tmp_path / before.name
    shutil.copytree(before, run)
    asked, busy = served
    if refused:
        busy.add("geosearch")

    _, early = _run(capsys, "prefetch-references", "--early", "--run", str(run))
    counts = early["data"]["early"]
    assert early["status"] == "ok" and counts["searches"] > 1
    assert counts["failed" if refused else "answered"] == counts["searches"]
    assert all("list=geosearch" in url for url in asked)
    asked.clear()
    busy.clear()
    for part in ("picks", "alternatives"):
        _run(capsys, "prefetch-references", "--part", part, "--run", str(run))

    searched = [url for url in asked if "list=geosearch" in url]
    assert bool(searched) is refused
    assert _found(run) == _found(whole)
    assert _shown(capsys, run) == _shown(capsys, whole)
